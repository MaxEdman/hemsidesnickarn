// Schema for one client's site. One JSON file per client in /site/clients/<slug>.json.
//
// RULE: only facts we have verified go in without a flag. Anything we assumed for the
// preview (services, years in business, certifications...) is listed in `assumed`, so it
// gets confirmed with the owner before the site goes live. `npm run check` prints them.

export interface Service {
  title: string;
  text: string;
  icon?: 'brush' | 'roller' | 'house' | 'wallpaper' | 'wrench' | 'bolt' | 'pipe' | 'roof' | 'tile' | 'hammer' | 'drop' | 'shield';
  // Optional deep content -> generates its own page at /tjanster/<slug>/ (the single biggest
  // SEO/AI lever: business sites are the most-cited source in AI local answers, and one page
  // per service gives Google and AI a specific, quotable answer for "<service> i <ort>").
  // Write GENERAL, true trade knowledge + how this company works. No invented facts.
  slug?: string;                 // default: slugified title
  details?: {
    summary: string;             // answer-first: 2–3 sentences, uses the company name + city
    includes?: string[];         // what the job typically includes
    process?: string[];          // steps (falls back to the generic 4 steps)
    good?: string[];             // "bra att veta" – practical facts customers ask about
    faq?: { q: string; a: string }[];
    priceFactors?: string[];     // "Vad påverkar priset?" – cost pages are what AI cites for cost questions
    priceFrom?: number;          // ONLY a price the owner has confirmed (kr, incl. moms) -> shown + schema
    rot?: boolean;               // override client.rot for this service (false for B2B / new builds)
  };
}

export interface Client {
  slug: string;
  trade: string;                 // e.g. "Målare", "Elektriker" – used in copy and SEO
  schemaType: string;            // schema.org type: HousePainter, Electrician, Plumber, RoofingContractor, GeneralContractor
  name: string;
  tagline: string;
  intro: string;
  phone: string;                 // as displayed, e.g. "073-631 01 64"
  email?: string;
  address?: { street: string; postcode: string; city: string };
  orgNr?: string;
  serviceArea: string[];         // e.g. ["Göteborg", "Mölndal", "Partille"]
  services: Service[];
  usps: string[];                // short trust points shown under the hero
  about: { heading: string; text: string[] };
  rot: boolean;                  // show ROT-avdrag section
  formHint?: string;             // placeholder in the quote form's description field
  googleMapsUrl?: string;        // link to their Google listing ("Se omdömen på Google")
  hours?: string;                // e.g. "Mån–fre 07–17"
  theme: 'navy' | 'forest' | 'slate' | 'terracotta' | 'charcoal';
  form: {
    provider: 'none' | 'web3forms';
    accessKey?: string;          // Web3Forms access key (set when the client buys)
  };
  preview?: {
    enabled: boolean;
    madeBy: string;              // who made the concept – shown in the preview banner
    contact: string;             // how the owner reaches us
    demo?: boolean;              // fictional showcase company (different banner text)
  };
  assumed?: string[];            // things to confirm with the owner before launch

  // ---- Visibility (Google + AI assistants) ----
  siteUrl?: string;              // live canonical URL, e.g. "https://vgtak.se" (enables canonical, sitemap, OG)
  founded?: number;              // year founded – a fact AI assistants like to cite
  certifications?: (string | { name: string; url?: string })[]; // url = public register entry (Elsäkerhetsverket, Säker Vatten, BKR…) – AI cites registers
  sameAs?: string[];             // the SAME business elsewhere: Google Maps, Facebook, hitta.se, Reco, allabolag...
  openingHours?: string[];       // schema.org format, e.g. ["Mo-Fr 07:00-17:00"]
  faq?: { q: string; a: string }[]; // extra Q&A on top of the generated defaults
  projects?: {                  // real reference jobs (first-hand content Google calls 'non-commodity')
    title: string; place?: string; text: string; service?: string; // service = Service.title
    images?: { src: string; alt: string; width: number; height: number }[]; // src under /media/<slug>/
  }[];
  updated?: string;              // YYYY-MM-DD of the last real content change (visible + dateModified + sitemap)
  reviewUrl?: string;            // Google "write a review" link (default: derived from googleMapsUrl's place_id)
  geo?: { lat: number; lng: number };
  indexNowKey?: string;          // live sites: 32 hex chars; served at /<key>.txt, used by scripts/indexnow.mjs

  // ---- Prospect audit (used by the personal visibility guide on preview sites) ----
  searchTerm?: string;           // what customers type, e.g. "takläggare" (default: trade in lower case)
  audit?: {
    website: 'none' | 'dead' | 'outdated' | 'ok';
    note?: string;               // one factual sentence about what we found
    schema?: boolean;            // false = we verified the site has no schema.org business markup
  };
}
