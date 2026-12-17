# Den Sidste Skrue

The website for tømrer Kasper Holm Bach. An Astro site with a small Python
server for local runs and for receiving quote requests.

## Run it

Astro 7 needs Node 22.23.4 or newer.

```bash
npm install
npm run build
python3 server.py 8040
```

`server.py` serves `dist/` and stores each quote request, with its photos,
in a folder under `leads/`.

## Where things live

| What | Where |
|---|---|
| Company name, phone, e-mail, CVR, Instagram, `indexable` | `src/data/site.json` |
| Work areas | `src/data/areas.json` |
| Services, one page each under `/vi-udfoerer/` | `src/content/services/` |
| Questions and answers on the front page | `src/data/spoergsmaal.json` |
| Customer reviews | `src/data/reviews.json` |
| Photos | `src/assets/fotos/` |
| Pages | `src/pages/` |
| Header, closing line and footer | `src/layouts/Base.astro` |
| The sections of the front page | `src/components/` |
| The photos in the arch at the top of the front page | `slides` in `src/components/Hero.astro` |
| Styles and behaviour | `public/styles.css`, `public/app.js` |
| Icons, logo for search engines, image for shared links | `public/favicon.*`, `apple-touch-icon.png`, `logo.png`, `og.png` |
| Structured data about the firm and its services | `src/lib/schema.ts` |
| Blog posts | `src/content/blog/<slug>.md` |
| Blog topics and their texts | `src/lib/blog.ts` |
| The glossary | `src/data/ordbog.json` |

## Common changes

- **Add a review:** add `{"text": "…", "name": "…", "source": "Google"}` to
  `src/data/reviews.json`. Only `text` is required. The section appears on
  the front page once there is at least one review, and only real reviews
  belong there.
- **Turn on Instagram:** set `instagram.url` in `src/data/site.json` to the
  profile's address, and the section appears with a link to it. Set
  `instagram.feed` to a Behold JSON feed address
  (`https://feeds.behold.so/…`) to show the latest posts. The feed, its
  photos and the profile picture are read when the site is built and saved
  with the site, so visitors fetch nothing from Behold or Instagram. The
  posts run as tall cards in a row that scrolls sideways, ending in a card
  for the profile; arrows appear when the row is wider than the window.
  Behold's free plan refreshes the feed once a day, and the server checks
  it every three hours (see Publishing). If the feed or one of its photos
  cannot be read, only the profile card shows and the build log says why.
  The GitHub Pages workflow rebuilds its copy once a day; GitHub switches
  scheduled runs off in a public repository after 60 days without
  activity, so switch it back on under Actions if that happens.
- **Replace a stock photo:** put a photo with the same file name in
  `src/assets/fotos/`. Set `stockPhotos` to `false` in `site.json` when none
  are left, which removes the note about example photos from the footer.
- **Change the work areas:** edit `src/data/areas.json`. Each `photo` is a
  file name in `src/assets/fotos/` without `.jpg`. A `\u00ad` in a title is a
  soft hyphen: it marks where a long word may break on a narrow screen.
- **Add or change a service:** each Markdown file in `src/content/services/`
  is a page at `/vi-udfoerer/<file name>/` and a row on Vi udfører and the
  front page. The frontmatter holds the list text (`title`, `summary`), the
  page head (`heading`, `lead`, `photo`), `description` (for Google),
  `updated` (the day the text last changed, used in the sitemap),
  `includes`, `faq` and `guides` (blog slugs; the build fails if one does
  not exist). `area` and `order` decide where it is listed. The body is the
  running text; link to guides and other services root-relative. A guide
  links back to the service named in its own `service` field.
- **Search engines:** with `indexable` set to `true` in `src/data/site.json`,
  pages may be indexed, but only in a build for `domain` (the server's
  `SITE_URL`). The GitHub Pages copy and local builds always carry
  `noindex`, so Google never sees the site twice.

## Search engines and AI assistants

- The front page is the page for "tømrer i Aarhus", and each service page is
  the page for its own kind of job. Do not add near-identical pages per
  district. Texts are written the way Kasper talks to a customer, and only
  promise what the firm can stand behind.
- **No prices:** no page shows hourly rates or prices for work or materials
  (Kasper, 2026-12-16). Amounts in rules (AB-Forbruger, tax deduction,
  complaint and municipal fees) and worked examples are fine. The six price
  guides are gone; `_MOVED` in `server.py` sends their addresses on.
- **Fixed texts:** the slogan, the paragraph "Vi mener, at godt håndværk …"
  on the front page and the two first paragraphs on Om os are Kasper's own.
  Do not change a word or a comma in them.
- A page passes only its own title to `Base`, which adds the firm's name.
- The sitemap is `https://densidsteskrue.dk/sitemap.xml`, the only address to
  submit in Google Search Console. Services and posts take their date from
  `updated`; the other pages have theirs in `PAGES` in
  `src/pages/sitemap.xml.ts`, so change it when a page changes.
- `server.py` lets browsers keep hashed files for a year, and names the real
  page as canonical for each Markdown copy.
- **IndexNow:** after a release with changed pages, run
  `node deploy/indexnow.mjs` to tell Bing and the search engines that share
  with it. The key file in `public/` is public by design.

## Blog

`/blog/` holds guides written to be found on Google and quoted by AI
assistants such as ChatGPT, Claude and Perplexity. It is linked from the
footer, not from the front page.

Each post is a Markdown file whose frontmatter carries what the page is
built from: `title` (the question, as people search for it),
`description` (for Google), `answer` (the short answer at the top, written
to be quoted on its own), `facts`, `faq`, `sources`, `related` (slugs of
other posts), `category` (one of the ids in `src/lib/blog.ts`), `photo`
(a file name in `src/assets/fotos/`), the dates and, where one fits,
`service` (the service page the post links to). The build fails if a
field is missing or a `related` slug does not exist. In the body, link to
other pages root-relative (`/blog/tilbud-eller-overslag/`, `/#pris`); the
base path is added when the site is built.

What the build makes from them, besides the pages:

- structured data on every post (article, breadcrumbs, FAQ, and the firm as
  author and publisher), a glossary marked up as defined terms;
- `llms.txt` and `llms-full.txt` at the site root (both also cover the firm
  and its services), a plain Markdown copy of every post at `/blog/<slug>.md`, an RSS feed at `/blog/rss.xml`, and every
  post in `sitemap.xml` with its date.

Crawlers only read `robots.txt` and `llms.txt` at the root of a domain, so
they start working once the site has its own domain.

**When a post changes,** set `updated` to the day it changed. Rules go
out of date, so read the posts through once a year. The posts are written
in a neutral voice and say nothing about prices or the firm's own promises;
Kasper should read them before launch, and his own experience and photos
make them stronger.

## Motion

All movement is an extra layer in the last part of `public/styles.css`. It
is switched off for visitors who ask their device for reduced motion, and
the page is complete without JavaScript: sections that fade in as they are
reached are only hidden when the script is running.

## Publishing

The site runs on Håndfri's Hetzner server (91.98.223.238) as the compose
project `den-sidste-skrue` in `/opt/den-sidste-skrue`, built for
`https://densidsteskrue.dk`. Deploy the committed HEAD with:

```bash
DSS_HOST=root@91.98.223.238 deploy/hetzner/deploy.sh
```

The Docker image builds the site and serves it with `server.py`, which also
takes the quote form; requests land in the volume `den-sidste-skrue_leads`
(`docker exec den-sidste-skrue-site-1 ls leads`) and are mailed with their
files to kasper@densidsteskrue.dk (a Microsoft 365 mailbox) through
Bisgaard Solutions' Resend account, from hjemmeside@bisgaardsolutions.com
with the customer as reply-to. The Resend key is in
`/etc/den-sidste-skrue/mail.env` on the server (`RESEND_API_KEY=…`, mode
600); without it, requests are only stored. A request that could not be
mailed is logged with its folder name
(`docker logs den-sidste-skrue-site-1 2>&1 | grep 'not mailed'`).

The domain is routed by the one Caddy on the server, whose site block lives in telefonist's repo
(`deploy/hetzner/Caddyfile`); `densidsteskrue.91-98-223-238.sslip.io`
reaches the site whatever the domain's DNS says. The domain is registered
at one.com, where its A records for `@` and `www` point to the server.

Every three hours the server reads the Instagram feed and, if it holds
other posts than at the last rebuild, rebuilds the site from the last
deploy, so new posts appear without a deploy
(`deploy/hetzner/refresh-instagram.sh`). `deploy.sh` installs the job from
`deploy/hetzner/rebuild.cron` as `/etc/cron.d/den-sidste-skrue`; its output
is in `journalctl -t den-sidste-skrue`. A rebuild replaces the container,
so the site is away for a few seconds.

A push to `main` also builds a copy on GitHub Pages through
`.github/workflows/pages.yml`, for previews. `SITE_URL` and `SITE_BASE` set
the address a build is made for; without them it builds for the site root.
