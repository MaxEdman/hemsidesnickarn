// Everything that helps Google and AI assistants understand WHO the business is,
// WHAT they do and WHERE: structured data, FAQ, llms.txt, robots, sitemap.
import type { Client } from './types';

export const e164 = (phone: string) => phone.replace(/[^\d+]/g, '').replace(/^0/, '+46');
const list = (xs: string[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} och ${xs[xs.length - 1]}`);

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

export function jsonLd(c: Client, pageUrl?: string) {
  const id = (c.siteUrl ?? '') + '/#business';
  const business: Record<string, unknown> = {
    '@type': c.schemaType,
    '@id': id,
    name: c.name,
    description: c.intro,
    telephone: e164(c.phone),
    ...(c.email && { email: c.email }),
    ...(c.siteUrl && { url: c.siteUrl }),
    ...(c.address && { address: { '@type': 'PostalAddress', streetAddress: c.address.street, postalCode: c.address.postcode, addressLocality: c.address.city, addressCountry: 'SE' } }),
    areaServed: c.serviceArea.map((a) => ({ '@type': 'City', name: a })),
    knowsAbout: c.services.map((s) => s.title),
    hasOfferCatalog: {
      '@type': 'OfferCatalog', name: `${c.trade}tjänster`,
      itemListElement: c.services.map((s) => ({ '@type': 'Offer', itemOffered: { '@type': 'Service', name: s.title, description: s.text } })),
    },
    ...(c.founded && { foundingDate: String(c.founded) }),
    ...(c.openingHours && { openingHours: c.openingHours }),
    ...(c.certifications?.length && { hasCredential: c.certifications.map((n) => ({ '@type': 'EducationalOccupationalCredential', name: n })) }),
    ...(c.orgNr && { identifier: { '@type': 'PropertyValue', propertyID: 'Organisationsnummer', value: c.orgNr } }),
  };
  const sameAs = [c.googleMapsUrl, ...(c.sameAs ?? [])].filter(Boolean);
  if (sameAs.length) business.sameAs = sameAs;

  const faqPage = {
    '@type': 'FAQPage',
    ...(pageUrl && { url: pageUrl }),
    mainEntity: faqs(c).map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })),
  };
  return { '@context': 'https://schema.org', '@graph': [business, faqPage] };
}

/** llms.txt – a plain-language fact sheet for AI crawlers (emerging convention, cheap to add). */
export function llmsTxt(c: Client) {
  const lines = [
    `# ${c.name}`, '',
    `> ${c.name} är ${c.trade.toLowerCase()} i ${c.serviceArea[0]}. ${c.tagline}.`, '',
    '## Fakta',
    `- Bransch: ${c.trade}`,
    `- Område: ${c.serviceArea.join(', ')}`,
    `- Telefon: ${c.phone}`,
    ...(c.email ? [`- E-post: ${c.email}`] : []),
    ...(c.address ? [`- Adress: ${c.address.street}, ${c.address.postcode} ${c.address.city}`] : []),
    ...(c.founded ? [`- Grundat: ${c.founded}`] : []),
    ...(c.orgNr ? [`- Org.nr: ${c.orgNr}`] : []),
    ...(c.certifications?.length ? [`- Behörigheter/certifieringar: ${c.certifications.join(', ')}`] : []),
    ...(c.rot ? ['- ROT-avdrag: ja, dras direkt på fakturan'] : []),
    '', '## Tjänster',
    ...c.services.map((s) => `- ${s.title}: ${s.text}`),
    '', '## Vanliga frågor',
    ...faqs(c).flatMap((f) => [`### ${f.q}`, f.a, '']),
  ];
  return lines.join('\n');
}
