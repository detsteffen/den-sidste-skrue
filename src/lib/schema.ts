import type { Service } from './services';
import { site, url } from './site';

/** Returns the full address of a site path, base and host included. */
export function absolute(path = ''): string {
  return new URL(url(path), import.meta.env.SITE).href;
}

/** Returns a title without the soft hyphens that mark line breaks. */
export function plain(title: string): string {
  return title.replaceAll('\u00ad', '');
}

const serviceId = (id: string) => absolute(`vi-udfoerer/${id}/#ydelse`);

/**
 * The firm as schema.org sees it; other pages point to it by its id. The
 * address has no street on purpose: the firm has no address for visits.
 */
export const business = {
  '@type': 'GeneralContractor',
  '@id': absolute('#firma'),
  name: site.name,
  description: site.about,
  slogan: site.slogan,
  url: absolute(),
  logo: absolute('logo.png'),
  image: absolute('og.png'),
  telephone: site.phoneHref,
  email: site.email,
  identifier: {
    '@type': 'PropertyValue',
    propertyID: 'CVR',
    value: site.cvr,
  },
  address: {
    '@type': 'PostalAddress',
    addressLocality: site.city,
    addressCountry: 'DK',
  },
  founder: { '@type': 'Person', name: site.owner },
  areaServed: [
    { '@type': 'City', name: site.city },
    ...site.districts.map((name) => ({ '@type': 'Place', name })),
  ],
  ...(site.instagram.url && { sameAs: [site.instagram.url] }),
};

/** The website, which tells Google what to call the site in its results. */
export const website = {
  '@type': 'WebSite',
  '@id': absolute('#website'),
  name: site.name,
  url: absolute(),
  inLanguage: 'da-DK',
  publisher: { '@id': business['@id'] },
};

/** Returns a service as schema.org sees it, provided by the firm. */
export function serviceSchema({ id, data }: Service) {
  return {
    '@type': 'Service',
    '@id': serviceId(id),
    name: plain(data.heading),
    serviceType: plain(data.title),
    description: data.description,
    url: absolute(`vi-udfoerer/${id}/`),
    provider: { '@id': business['@id'] },
    areaServed: { '@type': 'City', name: site.city },
  };
}

/** Returns the firm's services as a catalogue that points to their pages. */
export function offerCatalog(services: Service[]) {
  return {
    '@type': 'OfferCatalog',
    name: site.trade,
    itemListElement: services.map(({ id, data }) => ({
      '@type': 'Offer',
      itemOffered: {
        '@type': 'Service',
        '@id': serviceId(id),
        name: plain(data.title),
        url: absolute(`vi-udfoerer/${id}/`),
      },
    })),
  };
}

/** Returns questions and answers as a schema.org FAQ page. */
export function faqPage(faq: { q: string; a: string }[]) {
  return {
    '@type': 'FAQPage',
    mainEntity: faq.map(({ q, a }) => ({
      '@type': 'Question',
      name: q,
      acceptedAnswer: { '@type': 'Answer', text: a },
    })),
  };
}

/** Returns a schema.org breadcrumb trail from the front page down. */
export function breadcrumbs(trail: { path: string; name: string }[]) {
  return {
    '@type': 'BreadcrumbList',
    itemListElement: [{ path: '', name: 'Forside' }, ...trail].map(
      ({ path, name }, index) => ({
        '@type': 'ListItem',
        position: index + 1,
        name,
        item: absolute(path),
      }),
    ),
  };
}
