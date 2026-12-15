import type { APIRoute } from 'astro';
import terms from '../data/ordbog.json';
import { allPosts, postMarkdown } from '../lib/posts';
import { allServices, serviceMarkdown } from '../lib/services';
import { site } from '../lib/site';

// Every service, guide and the glossary as one Markdown text, for AI assistants.
export const GET: APIRoute = async () => {
  const glossary = [
    '# Ordbog: byggeord på almindeligt dansk',
    terms.map(({ term, definition }) => `- **${term}**: ${definition}`).join('\n'),
  ].join('\n\n');
  return new Response(
    [
      `${site.name} v/ ${site.owner}. ${site.about} Telefon ${site.phone}.`,
      ...(await allServices()).map(serviceMarkdown),
      ...(await allPosts()).map(postMarkdown),
      glossary,
    ].join('\n\n---\n\n') + '\n',
    { headers: { 'Content-Type': 'text/plain; charset=utf-8' } },
  );
};
