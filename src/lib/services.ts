import { getCollection, type CollectionEntry } from 'astro:content';
import { absolute, plain } from './schema';

export type Service = CollectionEntry<'services'>;

/** Returns every service in the order Vi udfører lists them. */
export async function allServices(): Promise<Service[]> {
  return (await getCollection('services')).sort(
    (a, b) => a.data.order - b.data.order,
  );
}

/** Returns a service as plain Markdown with full addresses, for AI assistants. */
export function serviceMarkdown({ id, data, body = '' }: Service): string {
  return [
    `# ${plain(data.heading)}`,
    absolute(`vi-udfoerer/${id}/`),
    `> ${data.lead}`,
    data.includes.map((item) => `- ${item}`).join('\n'),
    body.trim().replaceAll('](/', `](${absolute()}`),
    '## Ofte stillede spørgsmål',
    data.faq.map(({ q, a }) => `### ${q}\n\n${a}`).join('\n\n'),
  ].join('\n\n');
}
