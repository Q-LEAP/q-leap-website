// « Sessions de formation à venir » lists (The Events Calendar list view exported from WordPress) on
// the home pages and the training calendars, generated from the same sessions as the training pages
// (content/trainings/*.json). Only sessions that are not over are written; the build runs every
// night (build-content.yml), and assets/js/main.js (initPastSessions) also hides a session that ended
// since the last build, so a past date is never shown as upcoming.
//
// Only the list rows and the Event JSON-LD of the block are rewritten: header, search bar,
// navigation and styles stay those of the exported page.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadContent, priceValue } from './build.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const SITE = 'https://q-leap.eu';

// The home pages keep a short list; the calendars show every upcoming session.
const PAGES = [
  { file: 'index.html', lang: 'fr', prefix: '', limit: 3 },
  { file: 'en/index.html', lang: 'en', prefix: '../', limit: 3 },
  { file: 'calendrier-formation/index.html', lang: 'fr', prefix: '../', limit: Infinity },
  { file: 'en/training-calendar/index.html', lang: 'en', prefix: '../../', limit: Infinity },
];

const WORDS = {
  fr: {
    months: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
    weekdays: ['dim', 'lun', 'mar', 'mer', 'jeu', 'ven', 'sam'],
    price: (value) => `€${value}`,
    empty: 'Aucune session programmée pour le moment.',
    catalogue: 'Voir toutes nos formations',
    cataloguePath: 'training/',
  },
  en: {
    months: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    weekdays: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
    price: (value) => `${value}€`,
    empty: 'No session scheduled at the moment.',
    catalogue: 'See all our trainings',
    cataloguePath: 'en/training/',
  },
};

const LIST_START = '<div class="tribe-events-calendar-list">';
const LIST_END = '<nav class="tribe-events-calendar-list-nav';
const JSONLD = /<script type="application\/ld\+json">\s*\[\{"@context":"http:\/\/schema\.org","@type":"Event"[\s\S]*?<\/script>/;

const escapeText = (text) => String(text ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escapeAttribute = (text) => escapeText(text).replace(/"/g, '&quot;');
const plain = (html) => String(html || '').replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
const firstSentence = (text) => (text.match(/^.*?[.!?](?=\s|$)/) || [text])[0];
// Titles keep WordPress's typographic dash, as on the exported rows.
const wpTitle = (title) => escapeText(title).replace(/ - /g, ' &#8211; ');
const dateParts = (iso) => iso.split('-').map(Number);
const weekday = (iso) => { const [y, m, d] = dateParts(iso); return new Date(Date.UTC(y, m - 1, d)).getUTCDay(); };
const dayMonth = (iso, words) => { const [, m, d] = dateParts(iso); return `${d} ${words.months[m - 1]}`; };

export function upcomingSessions(content, lang, today) {
  const rows = [];
  for (const training of content.trainings) {
    const version = training[lang];
    if (training.status === 'draft' || !version?.slug) continue;
    for (const session of version.sessions || []) {
      const end = session.end || session.start;
      if (end >= today) rows.push({ training, version, start: session.start, end, format: session.format || '' });
    }
  }
  return rows.sort((a, b) => a.start.localeCompare(b.start) || (a.training.order ?? 0) - (b.training.order ?? 0));
}

function rowHtml(row, lang, prefix) {
  const words = WORDS[lang];
  const image = (lang === 'en' ? row.training.imageEn : row.training.image)?.card || {};
  const href = `${prefix}${lang === 'en' ? 'en/' : ''}trainings/${row.version.slug}/`;
  const title = wpTitle(row.version.title);
  const description = firstSentence(plain(row.version.description));
  const price = priceValue(row.version.price);
  const srcset = (image.srcset || []).map((entry) => `${prefix}${entry}`).join(', ');
  const dates = row.start === row.end
    ? `<span class="tribe-event-date-start">${dayMonth(row.start, words)}</span>`
    : `<span class="tribe-event-date-start">${dayMonth(row.start, words)}</span>-<span class="tribe-event-date-end">${dayMonth(row.end, words)}</span>`;
  const [, , day] = dateParts(row.start);
  return `
				<div  class="tribe-common-g-row tribe-events-calendar-list__event-row" data-session-end="${row.end}">

	<div class="tribe-events-calendar-list__event-date-tag tribe-common-g-col">
	<time class="tribe-events-calendar-list__event-date-tag-datetime" datetime="${row.start}" aria-hidden="true">
		<span class="tribe-events-calendar-list__event-date-tag-weekday">
			${words.weekdays[weekday(row.start)]}		</span>
		<span class="tribe-events-calendar-list__event-date-tag-daynum tribe-common-h5 tribe-common-h4--min-medium">
			${day}		</span>
	</time>
</div>

	<div class="tribe-events-calendar-list__event-wrapper tribe-common-g-col">
		<article  class="tribe-events-calendar-list__event tribe-common-g-row tribe-common-g-row--gutters tribe_events type-tribe_events status-publish has-post-thumbnail hentry statut_de_la_formation-open-for-registration" >
			<div class="tribe-events-calendar-list__event-featured-image-wrapper tribe-common-g-col">
	<a
		href="${href}"
		title="${title}"
		rel="bookmark"
		class="tribe-events-calendar-list__event-featured-image-link"
		tabindex="-1"
	>
		<img
			src="${prefix}${escapeAttribute(image.src || '')}"
							srcset="${escapeAttribute(srcset)}"
										alt=""
						class="tribe-events-calendar-list__event-featured-image"
			width="${image.width || 850}"
			height="${image.height || 600}"
			loading="lazy"
		/>
	</a>
</div>

			<div class="tribe-events-calendar-list__event-details tribe-common-g-col">

				<header class="tribe-events-calendar-list__event-header">

<div class="tribe-events-calendar-list__event-datetime-wrapper tribe-common-b2">
		<time class="tribe-events-calendar-list__event-datetime" datetime="${row.start}">
		${dates}	</time>
	</div>

<h3 class="tribe-events-calendar-list__event-title tribe-common-h6 tribe-common-h4--min-medium">
	<a
		href="${href}"
		title="${title}"
		rel="bookmark"
		class="tribe-events-calendar-list__event-title-link ddd tribe-common-anchor-thin"
	>
		${title}	</a>
</h3>
									</header>

				<div class="tribe-events-calendar-list__event-description tribe-common-b2 tribe-common-a11y-hidden">
	<p>${escapeText(description)}</p>
</div>
${price ? `				<div class="tribe-events-c-small-cta tribe-common-b3 tribe-events-calendar-list__event-cost">
	<span class="tribe-events-c-small-cta__price">
		${words.price(Number(price))}	</span>
</div>
` : ''}
			</div>
		</article>
	</div>

</div>
`;
}

function listHtml(rows, lang, prefix) {
  const words = WORDS[lang];
  const parts = [LIST_START, '\n'];
  let month = '';
  for (const row of rows) {
    const current = row.start.slice(0, 7);
    if (current !== month) {
      const [y, m] = dateParts(current);
      parts.push(`
				<h2 class="tribe-events-calendar-list__month-separator" data-session-month="${current}">
	<time
		class="tribe-events-calendar-list__month-separator-text tribe-common-h7 tribe-common-h6--min-medium tribe-common-h--alt"
		datetime="${current}"
	>
		${words.months[m - 1]} ${y}	</time>
</h2>
`);
      month = current;
    }
    parts.push(rowHtml(row, lang, prefix));
  }
  // Shown by initPastSessions when every session written here is over, or at once if none is left.
  parts.push(`
				<p class="tribe-events-calendar-list__no-session" data-session-empty${rows.length ? ' hidden' : ''}>${words.empty} <a href="${prefix}${words.cataloguePath}">${words.catalogue}</a></p>
		</div>

		`);
  return parts.join('');
}

function eventNodes(rows, lang) {
  return rows.map((row) => {
    const url = `${SITE}/${lang === 'en' ? 'en/' : ''}trainings/${row.version.slug}/`;
    const image = (lang === 'en' ? row.training.imageEn : row.training.image)?.socialUrl;
    const price = priceValue(row.version.price);
    const online = /virtual|online|distance/i.test(row.format);
    const onsite = /onsite|présentiel|classroom/i.test(row.format);
    const node = {
      '@context': 'https://schema.org', '@type': 'EducationEvent', name: plain(row.version.title),
      description: firstSentence(plain(row.version.description)), url,
      eventStatus: 'https://schema.org/EventScheduled',
      eventAttendanceMode: online && onsite ? 'https://schema.org/MixedEventAttendanceMode'
        : online ? 'https://schema.org/OnlineEventAttendanceMode' : 'https://schema.org/OfflineEventAttendanceMode',
      startDate: row.start, endDate: row.end, inLanguage: lang,
      location: { '@type': 'Place', name: 'Q-Leap', address: { '@type': 'PostalAddress', streetAddress: '10B, rue des Mérovingiens', postalCode: 'L-8070', addressLocality: 'Bertrange', addressCountry: 'LU' } },
      organizer: { '@type': 'Organization', '@id': `${SITE}/#organization`, name: 'Q-Leap', url: `${SITE}/` },
    };
    if (image) node.image = `${SITE}${image}`;
    if (price) node.offers = { '@type': 'Offer', price, priceCurrency: 'EUR', url, availability: 'https://schema.org/InStock' };
    return node;
  });
}

export function updateCalendars({ today = new Date().toISOString().slice(0, 10), content = loadContent() } = {}) {
  const updated = [];
  for (const page of PAGES) {
    const file = path.join(ROOT, page.file);
    const html = fs.readFileSync(file, 'utf8');
    const start = html.indexOf(LIST_START);
    const end = html.indexOf(LIST_END, start);
    if (start < 0 || end < 0) throw new Error(`${page.file} : liste des sessions introuvable`);
    const rows = upcomingSessions(content, page.lang, today).slice(0, page.limit);
    let next = html.slice(0, start) + listHtml(rows, page.lang, page.prefix) + html.slice(end);
    // The calendars, unlike the home pages, did not load the static runtime rules (static.css).
    const staticCss = `<link rel="stylesheet" href="${page.prefix}assets/css/static.css">`;
    if (!next.includes(`${page.prefix}assets/css/static.css`)) next = next.replace('</head>', `${staticCss}\n</head>`);
    const jsonLd = `<script type="application/ld+json">\n${JSON.stringify(eventNodes(rows, page.lang))}\n</script>`;
    if (JSONLD.test(next)) next = next.replace(JSONLD, () => jsonLd);
    if (next !== html) { fs.writeFileSync(file, next); updated.push(page.file); }
  }
  return updated;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const updated = updateCalendars();
  console.log(updated.length ? `Sessions à venir mises à jour : ${updated.join(', ')}` : 'Sessions à venir déjà à jour');
}
