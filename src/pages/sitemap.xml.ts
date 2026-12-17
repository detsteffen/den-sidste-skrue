import type { APIRoute } from 'astro';
import { CATEGORY_IDS } from '../lib/blog';
import { allPosts, type Post } from '../lib/posts';
import { absolute } from '../lib/schema';
import { allServices } from '../lib/services';

// Pages that are not built from a content file, with the day each last
// changed. Google ignores lastmod on a site where the dates are not true.
const PAGES: Record<string, string> = {
  '': '2026-12-16',
  'vi-udfoerer/': '2026-12-15',
  'om-os/': '2026-12-15',
  'blog/ordbog/': '2026-12-17',
  'privatliv/': '2026-11-29',
};

const newest = (posts: Post[]) =>
  new Date(Math.max(...posts.map(({ data }) => data.updated.valueOf())));

export const GET: APIRoute = async () => {
  const posts = await allPosts();
  const entries = [
    ...Object.entries(PAGES).map(([path, day]) => ({ path, updated: new Date(day) })),
    ...(await allServices()).map(({ id, data }) => ({
      path: `vi-udfoerer/${id}/`,
      updated: data.updated,
    })),
    { path: 'blog/', updated: newest(posts) },
    ...CATEGORY_IDS.map((id) => ({
      path: `blog/emne/${id}/`,
      updated: newest(posts.filter(({ data }) => data.category === id)),
    })),
    ...posts.map(({ id, data }) => ({ path: `blog/${id}/`, updated: data.updated })),
  ].map(({ path, updated }) =>
    `<url><loc>${absolute(path)}</loc>` +
    `<lastmod>${updated.toISOString().slice(0, 10)}</lastmod></url>`);
  return new Response(
    '<?xml version="1.0" encoding="UTF-8"?>' +
      `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${entries.join('')}</urlset>`,
    { headers: { 'Content-Type': 'application/xml' } },
  );
};
