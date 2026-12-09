// Everything that helps Google and AI assistants understand WHO the business is,
// WHAT they do and WHERE: structured data, FAQ, llms.txt, robots, sitemap.
//
// What the research (Dec 2026) says matters, and how this file follows it:
//  - The business's own site is the most-cited source in AI local answers -> one page per
//    service, answer-first text, facts phrased with the company name (quotable on their own).
//  - Schema doesn't rank by itself, but it removes ambiguity: one connected @graph where the
//    business, website, pages, services and FAQ all point at the same @id.
//  - Freshness: honest dateModified from client.updated (not "today" on every build).
//  - FAQ rich results are gone from Google (May 2026); FAQPage markup is still valid and the
//    visible Q&A is what AI assistants quote – so we keep both.
//  - Never self-serving review markup (aggregateRating on your own LocalBusiness is against
//    Google's guidelines). Reviews live on Google; we link to them.
import type { Client, Service } from './types';
import { absUrl, servicePath, updated, creds } from './client';

export const e164 = (phone: string) => phone.replace(/[^\d+]/g, '').replace(/^0/, '+46');
export const list = (xs: string[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} och ${xs[xs.length - 1]}`);

const ID = {
  business: () => absUrl('#business'),
  website: () => absUrl('#website'),
  logo: () => absUrl('#logo'),
};

/** One-paragraph, quotable summary – shown high on the home page ("answer-first"). */
export function summary(c: Client) {
  const parts = [
    `${c.name} är ${c.trade.toLowerCase()} i ${c.serviceArea[0]}${c.address && c.address.city !== c.serviceArea[0] ? ` med bas i ${c.address.city}` : ''}`,
    ` och utför ${list(c.services.map((s) => s.title.toLowerCase()))}`,
    ` åt kunder i ${list(c.serviceArea)}.`,
  ];
  if (c.founded) parts.push(` Företaget grundades ${c.founded}.`);
  if (c.rot) parts.push(' Privatpersoner får ROT-avdrag direkt på fakturan.');
  parts.push(` Offert: ring ${c.phone}${c.email ? ` eller maila ${c.email}` : ''}.`);
  return parts.join('');
}

/** Q&A built from verified data + the client's own FAQ. Phrased with the company name,
 *  so answers stand on their own when quoted by an AI assistant. */
export function faqs(c: Client) {
  const out: { q: string; a: string }[] = [
    { q: `Vilka tjänster erbjuder ${c.name}?`,
      a: `${c.name} är ${c.trade.toLowerCase()} och erbjuder ${list(c.services.map((s) => s.title.toLowerCase()))}.` },
    { q: `Var utför ${c.name} uppdrag?`,
      a: `${c.name} tar uppdrag i ${list(c.serviceArea)}${c.address ? ` och utgår från ${c.address.city}` : ''}.` },
  ];
  if (c.rot) out.push({
    q: `Kan jag få ROT-avdrag när jag anlitar ${c.name}?`,
    a: `Ja. Som privatperson kan du få ROT-avdrag på arbetskostnaden när arbetet utförs i din bostad – 30 % av arbetskostnaden, upp till 50 000 kr per person och år. ${c.name} drar av ROT direkt på fakturan.` });
  out.push({
    q: `Hur får jag en offert från ${c.name}?`,
    a: `Ring ${c.phone}${c.email ? `, maila ${c.email}` : ''} eller fyll i offertformuläret på hemsidan och beskriv jobbet.` });
  return [...out, ...(c.faq ?? [])];
}

/** FAQ for one service page: the client's own + two that are always true. */
export function serviceFaqs(c: Client, s: Service) {
  const d = s.details;
  const kr = (n: number) => n.toLocaleString('sv-SE') + ' kr';
  const out = [...(d?.faq ?? [])];
  // Cost question – the kind AI assistants answer from price/answer pages. Never invent a price.
  if (d?.priceFactors?.length || d?.priceFrom) out.unshift({
    q: `Vad kostar ${s.title.toLowerCase()} i ${c.serviceArea[0]}?`,
    a: `${d.priceFrom ? `Hos ${c.name} börjar priset på ${kr(d.priceFrom)} inklusive moms. ` : ''}Priset beror främst på ${list((d.priceFactors ?? []).slice(0, 3).map((x) => x.charAt(0).toLowerCase() + x.slice(1)))}. ${c.name} lämnar en offert när de vet mer om jobbet${c.rot && d.rot !== false ? ', och som privatperson får du ROT-avdrag på arbetskostnaden' : ''}.`.replace('beror främst på .', 'beror på jobbets omfattning.') });
  out.push({ q: `Var utför ${c.name} ${s.title.toLowerCase()}?`,
    a: `${c.name} utför ${s.title.toLowerCase()} i ${list(c.serviceArea)}.` });
  if (c.rot && s.details?.rot !== false) out.push({ q: `Får man ROT-avdrag för ${s.title.toLowerCase()}?`,
    a: `Ja, om arbetet görs i din bostad och du är privatperson: 30 % av arbetskostnaden (max 50 000 kr per person och år). ${c.name} drar av det direkt på fakturan, så du betalar bara resten.` });
  return out;
}

function business(c: Client) {
  const b: Record<string, unknown> = {
    '@type': c.schemaType,
    '@id': ID.business(),
    name: c.name,
    description: summary(c),
    slogan: c.tagline,
    url: absUrl(''),
    telephone: e164(c.phone),
    ...(c.email && { email: c.email }),
    logo: { '@type': 'ImageObject', '@id': ID.logo(), url: absUrl('logo.png'), width: 512, height: 512 },
    image: absUrl('og.png'),
    ...(c.address && { address: { '@type': 'PostalAddress', streetAddress: c.address.street, postalCode: c.address.postcode, addressLocality: c.address.city, addressCountry: 'SE' } }),
    ...(c.geo && { geo: { '@type': 'GeoCoordinates', latitude: c.geo.lat, longitude: c.geo.lng } }),
    ...(c.googleMapsUrl && { hasMap: c.googleMapsUrl }),
    areaServed: c.serviceArea.map((a) => ({ '@type': 'City', name: a })),
    knowsAbout: c.services.map((s) => s.title),
    knowsLanguage: 'sv',
    contactPoint: { '@type': 'ContactPoint', contactType: 'customer service', telephone: e164(c.phone), ...(c.email && { email: c.email }), availableLanguage: 'Swedish', areaServed: 'SE' },
    hasOfferCatalog: {
      '@type': 'OfferCatalog', name: `${c.trade}tjänster`,
      itemListElement: c.services.map((s) => ({ '@type': 'Offer', itemOffered: { '@type': 'Service', name: s.title, description: s.text, ...(s.details && { '@id': absUrl(servicePath(s)) + '#service', url: absUrl(servicePath(s)) }) } })),
    },
    ...(c.founded && { foundingDate: String(c.founded) }),
    ...(c.openingHours && { openingHours: c.openingHours }),
    ...(creds.length && { hasCredential: creds.map((x) => ({ '@type': 'EducationalOccupationalCredential', name: x.name, ...(x.url && { url: x.url }) })) }),
    ...(c.orgNr && { identifier: { '@type': 'PropertyValue', propertyID: 'Organisationsnummer', value: c.orgNr }, taxID: c.orgNr }),
  };
  const sameAs = [c.googleMapsUrl, ...(c.sameAs ?? []), ...creds.map((x) => x.url)].filter(Boolean);
  if (sameAs.length) b.sameAs = sameAs;
  return b;
}

function serviceNode(c: Client, s: Service) {
  return {
    '@type': 'Service',
    '@id': absUrl(servicePath(s)) + '#service',
    name: s.title,
    serviceType: s.title,
    description: s.details?.summary ?? s.text,
    url: absUrl(servicePath(s)),
    provider: { '@id': ID.business() },
    areaServed: c.serviceArea.map((a) => ({ '@type': 'City', name: a })),
    ...(s.details?.priceFrom && { offers: { '@type': 'Offer', priceSpecification: { '@type': 'PriceSpecification', minPrice: s.details.priceFrom, priceCurrency: 'SEK', valueAddedTaxIncluded: true } } }),
  };
}

const faqNode = (url: string, items: { q: string; a: string }[]) => ({
  '@type': 'FAQPage', '@id': url + '#faq',
  mainEntity: items.map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })),
});

export type PageKind = { kind: 'home' } | { kind: 'service'; service: Service } | { kind: 'other'; path: string; name: string };

/** The full connected graph for one page. */
export function jsonLd(c: Client, page: PageKind, title: string, description: string) {
  const path = page.kind === 'home' ? '' : page.kind === 'service' ? servicePath(page.service) : page.path;
  const url = absUrl(path);
  const website = { '@type': 'WebSite', '@id': ID.website(), url: absUrl(''), name: c.name, inLanguage: 'sv-SE', publisher: { '@id': ID.business() } };
  const crumbs = [{ name: c.name, url: absUrl('') }];
  if (page.kind === 'service') crumbs.push({ name: page.service.title, url });
  if (page.kind === 'other') crumbs.push({ name: page.name, url });

  const webPage: Record<string, unknown> = {
    '@type': 'WebPage', '@id': url + '#webpage', url, name: title, description, inLanguage: 'sv-SE',
    isPartOf: { '@id': ID.website() },
    about: { '@id': page.kind === 'service' ? url + '#service' : ID.business() },
    primaryImageOfPage: { '@type': 'ImageObject', url: absUrl('og.png') },
    dateModified: updated,
    ...(crumbs.length > 1 && { breadcrumb: { '@id': url + '#breadcrumb' } }),
  };
  const graph: unknown[] = [business(c), website, webPage];
  if (crumbs.length > 1) graph.push({
    '@type': 'BreadcrumbList', '@id': url + '#breadcrumb',
    itemListElement: crumbs.map((b, i) => ({ '@type': 'ListItem', position: i + 1, name: b.name, item: b.url })),
  });
  if (page.kind === 'home') {
    graph.push(...c.services.filter((s) => s.details).map((s) => serviceNode(c, s)));
    graph.push(faqNode(url, faqs(c)));
  }
  if (page.kind === 'service') {
    graph.push(serviceNode(c, page.service));
    graph.push(faqNode(url, serviceFaqs(c, page.service)));
  }
  return { '@context': 'https://schema.org', '@graph': graph };
}

/** llms.txt – a plain-language fact sheet. Few AI crawlers read it yet (Ahrefs 2026: 97 % of
 *  files never fetched), but it costs nothing and mirrors the facts on the site. */
export function llmsTxt(c: Client) {
  const pages = c.services.filter((s) => s.details);
  const lines = [
    `# ${c.name}`, '',
    `> ${summary(c)}`, '',
    '## Fakta',
    `- Bransch: ${c.trade}`,
    `- Område: ${c.serviceArea.join(', ')}`,
    `- Telefon: ${c.phone}`,
    ...(c.email ? [`- E-post: ${c.email}`] : []),
    ...(c.address ? [`- Adress: ${c.address.street}, ${c.address.postcode} ${c.address.city}`] : []),
    ...(c.founded ? [`- Grundat: ${c.founded}`] : []),
    ...(c.orgNr ? [`- Org.nr: ${c.orgNr}`] : []),
    ...(creds.length ? [`- Behörigheter/certifieringar: ${creds.map((x) => x.url ? `${x.name} (${x.url})` : x.name).join(', ')}`] : []),
    ...(c.rot ? ['- ROT-avdrag: ja, dras direkt på fakturan'] : []),
    ...(c.googleMapsUrl ? [`- Omdömen: ${c.googleMapsUrl}`] : []),
    `- Senast uppdaterad: ${updated}`,
    '', '## Tjänster',
    ...c.services.map((s) => s.details ? `- [${s.title}](${absUrl(servicePath(s))}): ${s.details.summary}` : `- ${s.title}: ${s.text}`),
    '', '## Sidor',
    `- [Startsida](${absUrl('')})`,
    ...pages.map((s) => `- [${s.title} i ${c.serviceArea[0]}](${absUrl(servicePath(s))})`),
    '', '## Vanliga frågor',
    ...faqs(c).flatMap((f) => [`### ${f.q}`, f.a, '']),
  ];
  return lines.join('\n');
}
