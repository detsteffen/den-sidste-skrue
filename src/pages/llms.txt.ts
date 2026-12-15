import type { APIRoute } from 'astro';
import terms from '../data/ordbog.json';
import { CATEGORIES, CATEGORY_IDS } from '../lib/blog';
import { allPosts } from '../lib/posts';
import { absolute, plain } from '../lib/schema';
import { allServices } from '../lib/services';
import { site } from '../lib/site';

// A map of the site for AI assistants, following the llms.txt proposal
// (https://llmstxt.org): the guides link to their plain Markdown copies.
export const GET: APIRoute = async () => {
  const posts = await allPosts();
  const services = (await allServices()).map(({ id, data }) =>
    `- [${plain(data.heading)}](${absolute(`vi-udfoerer/${id}/`)}): ${data.description}`);
  const sections = CATEGORY_IDS.map((id) =>
    [
      `## ${CATEGORIES[id].title}`,
      ...posts
        .filter((post) => post.data.category === id)
        .map(({ id: slug, data }) =>
          `- [${data.title}](${absolute(`blog/${slug}.md`)}): ${data.description}`),
    ].join('\n'),
  );
  return new Response(
    [
      `# ${site.name}`,
      `> ${site.about}`,
      [
        'Fakta:',
        `- Firma: ${site.name} v/ ${site.owner}, CVR ${site.cvr}.`,
        '- Tømrerarbejde: vinduer, døre og Velux-vinduer, tag, renovering og ombygning, gulve og træterrasser.',
        '- Flisearbejde: badeværelser, køkkener og andre gulve og vægge.',
        '- VVS, el og kloak laves af autoriserede installatører.',
        `- Område: ${site.city} og omegn, blandt andet ${site.districts.join(', ')}.`,
        '- Kunder: boligejere og virksomheder, mindre forbedringer og større renoveringer.',
        `- Kontakt: telefon ${site.phone}, e-mail ${site.email}. Tilbud er uforpligtende og kan bestilles med billeder på ${absolute('#pris')}`,
        '- Priserne i guiderne er markedspriser med kilde og ikke firmaets egne priser.',
      ].join('\n'),
      'Siden har guides om priser, regler og forløb, når man skal have lavet ' +
        'badeværelse, fliser eller tømrerarbejde i Danmark. Hver guide har kilder ' +
        'og findes også som Markdown.',
      [
        '## Firmaet',
        `- [Forside og tilbud](${absolute()}): ${site.slogan}. Få et uforpligtende tilbud.`,
        `- [Vi udfører](${absolute('vi-udfoerer/')}): alle slags opgaver med en side til hver.`,
        `- [Om os](${absolute('om-os/')}): hvad firmaet står for, og hvordan en opgave forløber.`,
      ].join('\n'),
      ['## Ydelser', ...services].join('\n'),
      ...sections,
      [
        '## Ordbog',
        `- [Byggeord på almindeligt dansk](${absolute('blog/ordbog/')}): ${terms.length} ord forklaret kort.`,
      ].join('\n'),
      [
        '## Optional',
        `- [Alle ydelser, guides og ordbogen i én fil](${absolute('llms-full.txt')})`,
      ].join('\n'),
    ].join('\n\n') + '\n',
    { headers: { 'Content-Type': 'text/plain; charset=utf-8' } },
  );
};
