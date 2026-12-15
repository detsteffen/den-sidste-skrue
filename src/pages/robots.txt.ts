import type { APIRoute } from 'astro';
import { absolute } from '../lib/schema';

export const GET: APIRoute = () =>
  new Response(
    `User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: ${absolute('sitemap.xml')}\n`,
  );
