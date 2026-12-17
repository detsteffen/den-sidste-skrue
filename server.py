#!/usr/bin/env python3
"""Serves the built Den Sidste Skrue site and stores quote requests.

Static files come from dist/ (run `npm run build` first). POST /api/lead
takes the quote form as multipart/form-data and stores each request in its
own folder under leads/: lead.json plus the attached photos and drawings.
With RESEND_API_KEY, LEAD_FROM and LEAD_TO set, it also mails each request
and its files to LEAD_TO through Resend.

Usage: python3 server.py [port] [host]

The host defaults to 127.0.0.1; in a container it is 0.0.0.0, so the proxy
in front can reach it.
"""

import base64
from collections.abc import Mapping, Sequence
import datetime
import email
import email.message
import email.policy
import functools
import http
import http.server
import json
import logging
import os
import pathlib
import re
import secrets
import sys
import urllib.error
import urllib.request

_ROOT = pathlib.Path(__file__).parent
_LEADS = _ROOT / 'leads'
_FIELDS = ('name', 'phone', 'email', 'postcode', 'details')
_MAX_FILES = 8
_MAX_FILE_BYTES = 10 * 1024 * 1024
_MAX_BODY_BYTES = _MAX_FILES * _MAX_FILE_BYTES + 1024 * 1024
_RESEND_URL = 'https://api.resend.com/emails'
_SITE_URL = 'https://densidsteskrue.dk'
# Exchange Online refuses mails above about 35 MB and base64 adds a third,
# so the files are spread over as many mails as it takes.
_MAX_MAIL_FILE_BYTES = 20 * 1024 * 1024
# Resend refuses the whole mail if the reply address is malformed.
_EMAIL = re.compile(r'[^\s@]+@[^\s@]+\.[^\s@]+')
# The price guides were removed on 2026-12-17; their readers go to the page
# about the same kind of job.
_MOVED = {
    '/blog/priser': '/',
    '/blog/toemrer-timepris': '/',
    '/blog/pris-paa-flisearbejde': '/vi-udfoerer/fliser-paa-gulv-og-vaeg/',
    '/blog/hvad-koster-en-traeterrasse': '/vi-udfoerer/traeterrasser/',
    '/blog/hvad-koster-et-nyt-badevaerelse':
        '/vi-udfoerer/badevaerelsesrenovering/',
    '/blog/hvad-koster-et-nyt-tag': '/vi-udfoerer/tag-og-tagrenovering/',
}
# The stored file gets its extension from the declared type, never from
# the name the browser sent.
_EXTENSIONS = {
    'image/jpeg': '.jpg',
    'image/png': '.png',
    'image/webp': '.webp',
    'image/heic': '.heic',
    'image/heif': '.heif',
    'application/pdf': '.pdf',
}


def _parts(
    content_type: str,
    body: bytes,
) -> list[email.message.EmailMessage]:
    """Returns the parts of a multipart/form-data request body.

    Raises:
        ValueError: The body is not multipart/form-data.
    """
    header = f'Content-Type: {content_type}\r\n\r\n'.encode()
    message = email.message_from_bytes(
        header + body, policy=email.policy.HTTP)
    if message.get_content_type() != 'multipart/form-data':
        raise ValueError('Expected multipart/form-data.')
    return list(message.iter_parts())


def _read_lead(
    parts: list[email.message.EmailMessage],
) -> tuple[dict[str, str], list[tuple[str, bytes]], bool]:
    """Splits a submitted form into the lead and its attached files.

    Returns:
        The lead as stored in lead.json, one (file name, content) pair per
        attached file, and whether the hidden trap field was filled in.

    Raises:
        ValueError: A field is missing, or a file is too large, of a type
          we do not take, or one too many.
    """
    fields: dict[str, str] = {}
    files: list[tuple[str, bytes]] = []
    for part in parts:
        name = part.get_param('name', header='content-disposition')
        content = part.get_payload(decode=True)
        if name is None or content is None:
            raise ValueError('Malformed form part.')
        if name != 'files':
            fields[name] = content.decode('utf-8', 'replace').strip()
            continue
        kind = part.get_content_type()
        if kind not in _EXTENSIONS:
            raise ValueError(f'File type not accepted: {kind}')
        if len(content) > _MAX_FILE_BYTES:
            raise ValueError('A file is larger than 10 MB.')
        files.append((f'bilag-{len(files) + 1}{_EXTENSIONS[kind]}', content))
    if len(files) > _MAX_FILES:
        raise ValueError(f'More than {_MAX_FILES} files.')
    missing = [field for field in _FIELDS if not fields.get(field)]
    if missing:
        raise ValueError(f'Missing fields: {", ".join(missing)}')

    now = datetime.datetime.now().astimezone()
    lead = {
        'received': now.isoformat(timespec='seconds'),
        **{field: fields[field] for field in _FIELDS},
    }
    return lead, files, bool(fields.get('website'))


def _store(
    lead: dict[str, str],
    files: list[tuple[str, bytes]],
) -> pathlib.Path:
    """Writes the lead and its files to a new folder and returns it."""
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    folder = _LEADS / f'{stamp}-{secrets.token_hex(3)}'
    folder.mkdir(parents=True)
    for name, content in files:
        (folder / name).write_bytes(content)
    (folder / 'lead.json').write_text(
        json.dumps(lead, ensure_ascii=False, indent=2), encoding='utf-8')
    return folder


def _batches(
    files: Sequence[tuple[str, bytes]],
) -> list[list[tuple[str, bytes]]]:
    """Groups the files so that no mail carries more than the cap."""
    batches = [[]]
    size = 0
    for name, content in files:
        if batches[-1] and size + len(content) > _MAX_MAIL_FILE_BYTES:
            batches.append([])
            size = 0
        batches[-1].append((name, content))
        size += len(content)
    return batches


def _mail_text(lead: Mapping[str, str], file_count: int) -> str:
    files = f'{file_count} vedhæftet' if file_count else 'ingen'
    return (
        'Ny forespørgsel fra hjemmesiden.\n\n'
        f'Navn: {lead["name"]}\n'
        f'Telefon: {lead["phone"]}\n'
        f'E-mail: {lead["email"]}\n'
        f'Postnummer: {lead["postcode"]}\n'
        f'Billeder og tegninger: {files}\n\n'
        f'Opgaven:\n{lead["details"]}\n\n'
        'Svar på denne mail, så går svaret direkte til kunden.\n')


def _mail(lead: Mapping[str, str], files: Sequence[tuple[str, bytes]]) -> None:
    """Mails the lead and its files to LEAD_TO, if a Resend key is set.

    Raises:
        OSError: Resend could not be reached or refused a mail.
    """
    key = os.environ.get('RESEND_API_KEY')
    if not key:
        logging.warning('RESEND_API_KEY is not set, so no mail was sent.')
        return
    batches = _batches(files)
    subject = f'Ny forespørgsel fra {lead["name"]}, {lead["postcode"]}'
    for number, batch in enumerate(batches, start=1):
        mail = {
            'from': os.environ['LEAD_FROM'],
            'to': [os.environ['LEAD_TO']],
            'subject': (f'{subject} ({number} af {len(batches)})'
                        if len(batches) > 1 else subject),
            'text': _mail_text(lead, len(files)),
            'attachments': [
                {'filename': name,
                 'content': base64.b64encode(content).decode()}
                for name, content in batch
            ],
        }
        if _EMAIL.fullmatch(lead['email']):
            mail['reply_to'] = lead['email']
        request = urllib.request.Request(
            _RESEND_URL,
            data=json.dumps(mail).encode(),
            headers={
                'Authorization': f'Bearer {key}',
                'Content-Type': 'application/json',
                'User-Agent': 'den-sidste-skrue-site',
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=60):
                pass
        except urllib.error.HTTPError as e:
            raise OSError(f'Resend answered {e.code}: {e.read()!r}') from e
    logging.info('Mailed the lead received %s.', lead['received'])


class _Handler(http.server.SimpleHTTPRequestHandler):
    """Static file handler that also accepts quote requests."""

    # Without a charset, browsers and AI crawlers may read the Danish letters
    # in llms.txt and the Markdown copies of the guides as Latin-1.
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        '.md': 'text/markdown; charset=utf-8',
        '.txt': 'text/plain; charset=utf-8',
        # Python 3.12, which the container runs, knows neither of these.
        '.webp': 'image/webp',
        '.woff2': 'font/woff2',
    }

    def send_response(self, code, message=None):
        """Adds the headers browsers and search engines need to a file."""
        super().send_response(code, message)
        if code != http.HTTPStatus.OK:
            return
        # Files in _astro/ and links with ?v= get a new address when their
        # content changes; everything else is checked on each visit.
        hashed = self.path.startswith('/_astro/') or '?v=' in self.path
        self.send_header(
            'Cache-Control',
            'public, max-age=31536000, immutable' if hashed else 'no-cache')
        # The Markdown copy of a guide is for AI assistants; search engines
        # should show the page itself.
        page, extension = os.path.splitext(self.path)
        if extension == '.md':
            self.send_header('Link', f'<{_SITE_URL}{page}/>; rel="canonical"')

    def send_head(self):
        """Redirects the removed guides and their Markdown copies."""
        page = self.path.partition('?')[0].removesuffix('.md').rstrip('/')
        if page not in _MOVED:
            return super().send_head()
        self.send_response(http.HTTPStatus.MOVED_PERMANENTLY)
        self.send_header('Location', _MOVED[page])
        self.send_header('Content-Length', '0')
        self.end_headers()
        return None

    def send_error(self, code, message=None, explain=None):
        """Answers a missing page with the site's own 404 page."""
        if code != http.HTTPStatus.NOT_FOUND:
            super().send_error(code, message, explain)
            return
        page = (pathlib.Path(self.directory) / '404.html').read_bytes()
        self.send_response(code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(page)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(page)

    def list_directory(self, path):
        """Refuses directory listings; every page has its own index.html."""
        del path  # Unused: no folder is listed.
        self.send_error(http.HTTPStatus.NOT_FOUND)

    def do_POST(self):  # http.server name, so pylint: disable=invalid-name
        length = int(self.headers.get('Content-Length', 0))
        if self.path != '/api/lead' or not 0 < length <= _MAX_BODY_BYTES:
            self.send_error(http.HTTPStatus.BAD_REQUEST)
            return
        try:
            lead, files, trapped = _read_lead(_parts(
                self.headers.get('Content-Type', ''),
                self.rfile.read(length)))
        except ValueError as e:
            self.send_error(http.HTTPStatus.BAD_REQUEST, str(e))
            return
        # A filled trap field means a script wrote the form, not a person,
        # so it gets the same answer but nothing is kept or mailed.
        if not trapped:
            folder = _store(lead, files)
            try:
                _mail(lead, files)
            except OSError:
                # The request is kept either way, and the customer still
                # gets their answer; the log names the one to pass on.
                logging.exception('Lead %s is stored but not mailed.',
                                  folder.name)
        self.send_response(http.HTTPStatus.NO_CONTENT)
        self.end_headers()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8040
    host = sys.argv[2] if len(sys.argv) > 2 else '127.0.0.1'
    logging.basicConfig(
        level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    handler = functools.partial(_Handler, directory=str(_ROOT / 'dist'))
    # One thread per request, so a slow upload of photos does not hold up
    # every other visitor.
    with http.server.ThreadingHTTPServer((host, port), handler) as server:
        server.serve_forever()


if __name__ == '__main__':
    main()
