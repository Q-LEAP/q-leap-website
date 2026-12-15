#!/usr/bin/env python3
"""Section Formations (FR) : catalogue en grille (proposition A) et fiches détaillées.

Lancé par tools/trainings/build.mjs juste après la génération des pages. Il remplace, dans les pages
déjà générées, le bloc catalogue de training/ et le bloc formation de trainings/<slug>/ ; tout le
reste (header, footer, SEO, formulaire d'inscription) est celui du site.
Données : content/trainings/*.json (prix, sessions…) + content/training-programmes/<id>.json
(programme repris des PDF « Programme détaillé »). Styles et script : assets/css/formations.css,
assets/js/formations.js. Rejouable : les blocs sont repérés par des commentaires formations:*.
"""
import datetime
import glob
import html
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TODAY = datetime.date.today().isoformat()
SITE = "https://q-leap.eu/"
MAIL = "training@q-leap.eu"
MONTHS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTHS_SHORT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
LEVELS = {"Débutant": "debutant", "Intermédiaire": "intermediaire", "Avancé": "avance"}
LEVEL_LABEL = {"debutant": "Débutant", "intermediaire": "Intermédiaire", "avance": "Avancé"}

# Five simple domains instead of seven themes + four other filter groups.
DOMAINS = [
    ("istqb", "Certifications ISTQB"),
    ("ia", "IA & tests"),
    ("auto", "Automatisation"),
    ("ba", "Analyse métier & exigences"),
    ("process", "Maturité des tests"),
]
THEME_TO_DOMAIN = {
    "Certifications en Testing (ISTQB)": "istqb", "Fondamentaux": "istqb",
    "Intelligence Artificielle (IA)": "ia", "Automatisation": "auto",
    "Business Analysis & Ingénierie": "ba", "Méthodologies": "process",
}
ICON = {
    "clock": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
    "place": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
    "lang": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.7 3.7 5.7 3.7 9s-1.2 6.3-3.7 9c-2.5-2.7-3.7-5.7-3.7-9S9.5 5.7 12 3z"/></svg>',
    "search": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
    "arrow": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    "cert": '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 12l4 4 10-10"/></svg>',
}

e = html.escape


def strip_tags(text):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def price_number(text):
    """'1 650.00€ HTVA', '1.950€', '3 000€ HTVA' -> 1650, 1950, 3000 (the source data is inconsistent)."""
    digits = re.sub(r"[.,]00\b", "", text or "")
    digits = re.sub(r"[^\d]", "", digits)
    return int(digits) if digits else None


def euro(value):
    return f"{value:,}".replace(",", "\u00a0") + "\u00a0€" if value else "Sur demande"


def days(text):
    text = (text or "").strip()
    return f"{text} jours" if text.isdigit() else text


def languages(text):
    text = (text or "").replace("Anglais", "EN").replace("Français", "FR")
    return " · ".join(part.strip() for part in text.split(",") if part.strip())


def date_label(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def range_label(start, end):
    a, b = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end or start)
    if a == b:
        return date_label(start)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} {MONTHS[a.month - 1]} {a.year}"
    return f"{a.day} {MONTHS[a.month - 1]} – {b.day} {MONTHS[b.month - 1]} {b.year}"


def format_label(text):
    text = text or ""
    if text.startswith("Hybride"):
        return "Hybride : présentiel + e-learning"
    return "Présentiel ou classe virtuelle" if "Onsite" in text or "Live" in text else text


def load_trainings():
    trainings = []
    for path in sorted(glob.glob(os.path.join(ROOT, "content/trainings/*.json"))):
        raw = json.load(open(path, encoding="utf-8"))
        fr = raw["fr"]
        if raw.get("status") != "published":
            continue
        tid = os.path.basename(path)[:-5]
        filters = fr.get("filters", {})
        levels = [LEVELS[x] for x in filters.get("niveau", []) if x in LEVELS] or ["debutant"]
        domains = sorted({THEME_TO_DOMAIN[t] for t in filters.get("theme", []) if t in THEME_TO_DOMAIN})
        sessions = sorted((s for s in fr.get("sessions") or [] if s.get("start", "") >= TODAY), key=lambda s: s["start"])
        certified = "sans examen" not in (fr.get("certificate") or "").lower()
        content_path = os.path.join(ROOT, "content", "training-programmes", f"{tid}.json")
        content = json.load(open(content_path, encoding="utf-8")) if os.path.exists(content_path) else None
        image = (raw.get("image") or {}).get("card", {}).get("src", "")
        trainings.append({
            "id": tid, "order": raw.get("order", 99), "slug": fr["slug"], "title": strip_tags(fr["title"]),
            "short": short_title(strip_tags(fr["title"])), "desc": strip_tags(fr.get("description")),
            "price": price_number(fr.get("price")), "duration": days(fr.get("duration")),
            "languages": languages(fr.get("languages")) or "FR · EN", "certified": certified,
            "certificate": fr.get("certificate") or "", "levels": levels, "domains": domains or ["istqb"],
            "sessions": sessions, "image": "/" + image if image else "",
            "content": content, "programPdf": fr.get("programPdf"), "syllabusPdf": fr.get("syllabusPdf"),
            "seoTitle": fr.get("seoTitle") or fr["title"],
        })
    return sorted(trainings, key=lambda t: t["order"])


def short_title(title):
    """Full name kept (« Niveau Fondation » matters), only the noisy parts trimmed."""
    title = title.replace("CFTL / ISTQB®", "ISTQB® ").replace("ISTQB®  ", "ISTQB® ").replace(" - Automatiser ses tests avec l'IA", "")
    title = re.sub(r" - Formation certifiante.*$", "", title)
    return re.sub(r"\s+[–-]\s+", " – ", title).strip()


SITE = "https://q-leap.eu/"


def fiche_url(t):
    return f"/trainings/{t['slug']}/"


def site_url(path):
    return "/" + path.lstrip("/")


def image_src(path):
    return path


def tags(t, with_domain=True):
    out = []
    if with_domain:
        out.append(f'<span class="pf-tag">{e(dict(DOMAINS)[t["domains"][0]])}</span>')
    lv = t["levels"]
    label = LEVEL_LABEL[lv[0]] if len(lv) == 1 else "Tous niveaux" if len(lv) == 3 else f"{LEVEL_LABEL[lv[0]]} → {LEVEL_LABEL[lv[-1]]}"
    out.append(f'<span class="pf-tag pf-tag--level">{e(label)}</span>')
    if t["certified"]:
        out.append(f'<span class="pf-tag pf-tag--cert">{ICON["cert"]}Certifiante</span>')
    return f'<div class="pf-tags">{"".join(out)}</div>'


def next_session(t):
    if not t["sessions"]:
        return '<div class="pf-next pf-next--none">Prochaine session<b>Sur demande</b></div>'
    s = t["sessions"][0]
    d = datetime.date.fromisoformat(s["start"])
    more = len(t["sessions"]) - 1
    extra = f" · +{more} date{'s' if more > 1 else ''}" if more else ""
    return f'<div class="pf-next">Prochaine session<b>{d.day} {MONTHS_SHORT[d.month - 1]} {d.year}</b>{extra}</div>'


def data_attrs(t, groups):
    text = " ".join([t["title"], t["desc"], " ".join(dict(DOMAINS)[d] for d in t["domains"])])
    if t["content"]:
        text += " " + " ".join(m["title"] for m in t["content"].get("modules", []))
    return (f'data-item="{t["id"]}" data-domains="{" ".join(groups)}" data-levels="{" ".join(t["levels"])}" '
            f'data-cert="{1 if t["certified"] else 0}" data-next="{t["sessions"][0]["start"] if t["sessions"] else ""}" '
            f'data-price="{t["price"] or ""}" data-title="{e(t["short"])}" data-text="{e(text)}"')


def card(t, groups):
    img = f'<div class="pf-card-media"><img src="{image_src(t["image"])}" alt="" loading="lazy" width="850" height="372"></div>' if t["image"] else ""
    return f"""<article class="pf-card" {data_attrs(t, groups)}>
  {img}
  <div class="pf-card-body">
    {tags(t)}
    <h3><a href="{fiche_url(t)}">{e(t["short"])}</a></h3>
    <p class="pf-card-desc">{e(t["desc"])}</p>
    <ul class="pf-facts"><li>{ICON["clock"]}{e(t["duration"])}</li><li>{ICON["place"]}Luxembourg ou à distance</li><li>{ICON["lang"]}{e(t["languages"])}</li></ul>
    <div class="pf-card-foot"><div class="pf-price">{euro(t["price"])}<small>HTVA{", examen compris" if t["certified"] else ""}</small></div>{next_session(t)}</div>
  </div>
</article>"""



def agenda(trainings):
    events = sorted(((s, t) for t in trainings for s in t["sessions"]), key=lambda x: x[0]["start"])
    by_month = {}
    for s, t in events:
        by_month.setdefault(s["start"][:7], []).append((s, t))
    blocks = []
    for ym, items in by_month.items():
        y, m = map(int, ym.split("-"))
        rows = []
        for s, t in items:
            d = datetime.date.fromisoformat(s["start"])
            rows.append(f"""<div class="pf-session" data-session="{t['id']}">
  <div class="pf-date"><b>{d.day}</b><span>{MONTHS_SHORT[d.month - 1]}</span></div>
  <div><h4><a href="{fiche_url(t)}">{e(t["short"])}</a></h4><p>{e(range_label(s["start"], s["end"]))} · {e(t["duration"])} · {e(format_label(s["format"]))} · {euro(t["price"])} HTVA</p></div>
  <a class="pf-btn pf-btn--ghost" href="{fiche_url(t)}#reserver">Réserver</a>
</div>""")
        blocks.append(f'<section class="pf-month" data-month="{ym}"><h3>{MONTHS[m - 1]} {y}</h3>{"".join(rows)}</section>')
    return "".join(blocks)


def toolbar(chips_html, with_more=True):
    return f"""<div class="pf-toolbar">
  <div class="pf-toolbar-row">
    <label class="pf-search">{ICON["search"]}<span class="pf-visually-hidden">Rechercher une formation</span><input type="search" data-search placeholder="ISTQB, IA, automatisation, Test Manager…" autocomplete="off"></label>
    <div class="pf-chips" role="group" aria-label="Domaine">{chips_html}</div>
  </div>
  <div class="pf-toolbar-row">
    <button type="button" class="pf-chip pf-more-btn" data-more aria-expanded="false">Plus de filtres<span></span></button>
    <div class="pf-toolbar-row pf-extra" style="margin:0">
      <select class="pf-select" data-level aria-label="Niveau"><option value="">Tous niveaux</option><option value="debutant">Débutant</option><option value="intermediaire">Intermédiaire</option><option value="avance">Avancé</option></select>
      <label class="pf-toggle"><input type="checkbox" data-certified>Certifiante</label>
      <label class="pf-toggle"><input type="checkbox" data-scheduled>Date planifiée</label>
      <select class="pf-select" data-sort aria-label="Trier"><option value="next">Prochaine session</option><option value="az">De A à Z</option><option value="price">Prix croissant</option></select>
    </div>
    <span class="pf-count" data-count aria-live="polite"></span>
    <button type="button" class="pf-reset" data-reset hidden>Effacer</button>
  </div>
</div>"""


def empty_state():
    return f"""<div class="pf-empty" data-empty hidden><h3>Aucune formation ne correspond</h3>
<p>Essayez un autre mot, ou <button type="button" class="pf-reset" data-reset>effacez les filtres</button>. Une formation sur mesure ? <a class="pf-link" href="{site_url("contact/")}">Parlons-en</a>.</p></div>"""


def catalogue_a(trainings):
    counts = {k: sum(k in t["domains"] for t in trainings) for k, _ in DOMAINS}
    chips = "".join(f'<button type="button" class="pf-chip" data-domain-button="{k}" aria-pressed="false">{e(label)}<span>{counts[k]}</span></button>' for k, label in DOMAINS)
    cards = "".join(card(t, t["domains"]) for t in trainings)
    return f"""<section class="pf pf-section" data-catalogue aria-labelledby="pf-cat-title"><div class="pf-wrap">
  <div class="pf-cat-head">
    <div><p class="pf-eyebrow">Formations certifiantes · Luxembourg & à distance</p><h2 class="pf-title" id="pf-cat-title">Catalogue de formations</h2>
    <p class="pf-lead">{len(trainings)} formations en test logiciel, IA et analyse métier, de la première certification ISTQB au niveau avancé.</p></div>
    <div class="pf-tabs" role="tablist" aria-label="Affichage">
      <button type="button" class="pf-tab" role="tab" data-view="cards" aria-controls="pf-view-cards" aria-selected="true">Formations</button>
      <button type="button" class="pf-tab" role="tab" data-view="agenda" aria-controls="pf-view-agenda" aria-selected="false">Calendrier</button>
    </div>
  </div>
  {toolbar(chips)}
  <div id="pf-view-cards" role="tabpanel"><div class="pf-grid" data-list>{cards}</div>{empty_state()}</div>
  <div id="pf-view-agenda" role="tabpanel" hidden><div class="pf-agenda">{agenda(trainings)}</div></div>
</div></section>"""


def session_mail(t, s):
    """mailto link asking for one precise session; only facts already on the page go in it."""
    from urllib.parse import quote
    when = range_label(s["start"], s["end"])
    subject = f"Inscription : {t['short']} (session du {when})"
    body = (f"Bonjour,\n\nJe souhaite m'inscrire à la formation « {t['short']} », session du {when}.\n\n"
            "Prénom et nom :\nSociété :\nNombre de participants :\nTéléphone :\n\nMerci.")
    return f"mailto:{MAIL}?subject={quote(subject)}&body={quote(body)}"


def calendar(trainings, title="Calendrier des sessions", single=False):
    data = [{"id": t["id"], "title": t["short"], "domain": t["domains"][0], "start": s["start"], "end": s["end"] or s["start"],
             "when": range_label(s["start"], s["end"]), "duration": t["duration"], "format": format_label(s["format"]), "url": fiche_url(t),
             "mail": session_mail(t, s), "price": euro(t["price"]), "page": f"{SITE}trainings/{t['slug']}/"}
            for t in trainings for s in t["sessions"]]
    data.sort(key=lambda x: x["start"])
    if not data:
        return ""
    def item(x):
        name = "" if single else f"<span>{e(x['title'])}</span>"
        return (f'<li class="pf-cal-item" data-cal-item="{x["id"]}"><b>{e(x["when"])} · {e(x["duration"])}</b>{name}<small>{e(x["format"])}</small>'
                f'<div class="pf-cal-actions"><a class="pf-cal-mail" href="{e(x["mail"])}">Demander cette session</a></div></li>')
    fallback = "".join(item(x) for x in data)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    days = "".join(f"<span>{d}</span>" for d in ("lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."))
    return f"""<section class="pf-cal{' pf-cal--single' if single else ''}" data-calendar aria-labelledby="pf-cal-title">
  <div class="pf-cal-top"><div><h2 id="pf-cal-title">{e(title)}</h2><p>Chaque barre est une session complète, du premier au dernier jour. Cliquez dessus : un e-mail pré-rempli s'ouvre pour demander votre place à <a class="pf-link" href="mailto:{MAIL}">{MAIL}</a>.</p></div>
    <div class="pf-cal-nav"><button type="button" data-cal-prev aria-label="Mois précédent">‹</button><b data-cal-month aria-live="polite"></b><button type="button" data-cal-next aria-label="Mois suivant">›</button></div></div>
  <div class="pf-cal-head" aria-hidden="true">{days}</div>
  <div class="pf-cal-grid" data-cal-grid></div>
  <ul class="pf-cal-list" data-cal-list>{fallback}</ul>
  <script type="application/json" data-cal-data>{payload}</script>
</section>"""


# ---------------------------------------------------------------- variant E: synthesis (search + one row of chips, sessions strip, calendar)

def faq(t):
    """Questions answered only with facts already published on the page (price, exam, format, prerequisites)."""
    c = t["content"] or {}
    items = [
        ("Combien coûte la formation ?", f"{euro(t['price'])} HTVA par participant{', examen de certification compris' if t['certified'] else ''}. Pour un groupe ou une session en entreprise, contactez-nous pour un devis."),
        ("En quelle langue a lieu la formation ?", f"La formation est proposée en {t['languages'].replace(' · ', ', ').replace('EN', 'anglais').replace('FR', 'français').replace('DE', 'allemand')}."),
    ]
    if c.get("prerequisites"):
        items.insert(1, ("Faut-il un prérequis ?", c["prerequisites"]))
    if any("Live" in (s["format"] or "") and "Onsite" in (s["format"] or "") for s in t["sessions"]):
        items.insert(1, ("La formation est-elle à distance ou en présentiel ?", "Les sessions planifiées sont proposées en présentiel ou en classe virtuelle (Live Virtual Classroom)."))
    if t["certified"]:
        items.append(("L'examen est-il compris ?", f"Oui ({t['certificate']})."))
    return items


def fiche(t, trainings):
    c = t["content"] or {}
    facts = [("Durée", t["duration"]), ("Prix", f"{euro(t['price'])} HTVA"), ("Format", "Luxembourg ou à distance"),
             ("Langues", t["languages"]), ("Certification", "Examen compris" if t["certified"] else "Sans examen")]
    facts_bar = "".join(f"<li><dl><dt>{k}</dt><dd>{e(v)}</dd></dl></li>" for k, v in facts)
    sections = []
    intro = c.get("intro") or t["desc"]
    tagline = c.get("tagline")
    sections.append(f'<section aria-labelledby="pf-about"><h2 id="pf-about">La formation en bref</h2>{f"<p class=pf-intro>{e(tagline)}</p>" if tagline else ""}<p style="margin-top:14px">{e(intro)}</p></section>')
    if t["sessions"]:
        sections.append(calendar([t], "Les dates", single=True))
    if c.get("objectives"):
        lis = "".join(f"<li>{e(o)}</li>" for o in c["objectives"])
        sections.append(f'<section aria-labelledby="pf-goals"><h2 id="pf-goals">Ce que vous saurez faire</h2><ul class="pf-objectives">{lis}</ul></section>')
    if c.get("audience") or c.get("prerequisites"):
        aud = c.get("audience", "")
        if c.get("audienceList"):
            aud += " " + ", ".join(c["audienceList"]) + "."
        sections.append(f"""<section class="pf-two" aria-label="Public et prérequis">
  <div class="pf-box"><h3>Pour qui ?</h3><p>{e(aud.strip())}</p></div>
  <div class="pf-box"><h3>Prérequis</h3><p>{e(c.get("prerequisites", ""))}</p></div></section>""")
    if c.get("modules"):
        det = []
        for i, m in enumerate(c["modules"], 1):
            pts = "".join(f"<li>{e(p)}</li>" for p in m.get("points", []))
            body = f"<ul>{pts}</ul>" if pts else "<p>Détail communiqué à l'inscription.</p>"
            meta = m.get("day") or (f"{len(m['points'])} points" if m.get("points") else "")
            det.append(f'<details{" open" if i == 1 else ""}><summary><i>{i:02d}</i><span>{e(m["title"])}</span><small>{e(meta)}</small></summary><div class="pf-acc-body">{body}</div></details>')
        sections.append(f"""<section aria-labelledby="pf-prog"><div class="pf-acc-head"><h2 id="pf-prog">Programme</h2><button type="button" class="pf-acc-toggle" data-acc-toggle>Tout déplier</button></div>
<div class="pf-acc" data-acc>{"".join(det)}</div></section>""")
    extra = [(k, c.get(k)) for k in ("practice", "exam", "trainer") if c.get(k)]
    if extra:
        names = {"practice": "Pratique et préparation", "exam": "Examen", "trainer": "Votre formateur"}
        boxes = "".join(f'<div class="pf-box"><h3>{names[k]}</h3><p>{e(v)}</p></div>' for k, v in extra)
        sections.append(f'<section class="pf-two" aria-label="Pratique, examen, formateur">{boxes}</section>')
    q = "".join(f'<details><summary><span>{e(a)}</span></summary><div class="pf-acc-body"><p>{e(b)}</p></div></details>' for a, b in faq(t))
    sections.append(f'<section aria-labelledby="pf-faq"><h2 id="pf-faq">Questions fréquentes</h2><div class="pf-acc pf-faq">{q}</div></section>')
    related = [r for r in trainings if r["id"] != t["id"] and set(r["domains"]) & set(t["domains"])][:3]
    if related:
        rel = "".join(f'<a href="{fiche_url(r)}">{tags(r, with_domain=False)}<b>{e(r["short"])}</b><span>{e(r["duration"])} · {euro(r["price"])} HTVA</span></a>' for r in related)
        sections.append(f'<section aria-labelledby="pf-rel"><h2 id="pf-rel">Pour aller plus loin</h2><div class="pf-related">{rel}</div></section>')

    if t["sessions"]:
        slots = "".join(f'<li class="pf-slot"><label><input type="radio" name="pf-session" value="{s["start"]}" data-when="{e(range_label(s["start"], s["end"]))}" data-end="{s["end"] or s["start"]}" data-format="{e(format_label(s["format"]))}" data-mail="{e(session_mail(t, s))}"{" checked" if i == 0 else ""}><span><b>{e(range_label(s["start"], s["end"]))}</b><span>{e(format_label(s["format"]))}</span></span></label></li>' for i, s in enumerate(t["sessions"][:5]))
        slots_html = f'<h3>Choisir une session</h3><ul class="pf-slots">{slots}</ul>'
        cta = "Je m'inscris"
    else:
        slots_html = '<p class="pf-book-help" style="border:0;padding:0;margin-top:18px">Pas de date planifiée pour l\'instant. Écrivez-nous pour connaître les prochaines dates.</p>'
        cta = "Demander une date"
    docs = []
    for label, key in (("Programme détaillé (PDF)", "programPdf"), ("Syllabus officiel (PDF)", "syllabusPdf")):
        if t.get(key):
            docs.append(f'<a class="pf-link" href="{site_url(e(t[key]))}" target="_blank" rel="noopener">{label}</a>')
    aside = f"""<aside class="pf-aside" id="reserver" aria-label="Réserver">
  <div class="pf-book"><div class="pf-book-price">{euro(t["price"])}<small>HTVA / participant</small></div>
    {'<p class="pf-book-note">Examen de certification compris</p>' if t["certified"] else ""}
    {slots_html}
    <a class="pf-btn pf-btn--primary pf-btn--block" href="#form-ninja" data-register>{cta}</a>
    {f'<a class="pf-btn pf-btn--ghost pf-btn--block" href="{e(session_mail(t, t["sessions"][0]))}" data-mail-session>Demander cette session par e-mail</a>' if t["sessions"] else ""}
    {f'<button type="button" class="pf-btn pf-btn--ghost pf-btn--block" data-ics-session data-title="{e(t["short"])}" data-page="{SITE}trainings/{t["slug"]}/" hidden>Ajouter à mon agenda</button>' if t["sessions"] else ""}
    <a class="pf-btn pf-btn--ghost pf-btn--block" href="{site_url("contact/")}">Session pour mon équipe</a>
    <p class="pf-book-help">Une question ? <a class="pf-link" href="mailto:training@q-leap.eu">training@q-leap.eu</a> · <span class="pf-nowrap">+352 20 21 17</span></p></div>
  {f'<div class="pf-docs"><b>Documents</b>{"".join(docs)}</div>' if docs else ""}
</aside>"""
    mobile = f'<div class="pf-mobile-bar"><div class="pf-price">{euro(t["price"])}<small>{e(t["duration"])} · HTVA</small></div><a class="pf-btn pf-btn--primary" href="#reserver">{"Voir les sessions" if t["sessions"] else "Demander une date"}</a></div>'
    return f"""<div class="pf pf-fiche" data-fiche>
<div class="pf-facts-bar"><div class="pf-wrap"><ul>{facts_bar}</ul></div></div>
<div class="pf-section"><div class="pf-wrap pf-layout"><div class="pf-main">{"".join(sections)}</div>{aside}</div></div>
{mobile}</div>"""



# ---------------------------------------------------------------- pages du site

START, END = "<!-- formations:{0} -->", "<!-- /formations:{0} -->"


def relative(markup, depth):
    """The site works from any folder (test site under /q-leap-website/): root links become relative."""
    up = "../" * depth
    return re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{up}', markup)


def wrap(kind, markup):
    return START.format(kind) + markup + END.format(kind)


def swap_marked(page, kind, markup):
    a, b = page.find(START.format(kind)), page.find(END.format(kind))
    if a < 0 or b < 0:
        return None
    return page[:a] + wrap(kind, markup) + page[b + len(END.format(kind)):]


def with_assets(page, depth):
    up = "../" * depth
    if "assets/css/formations.css" not in page:
        page = page.replace("</head>", f'<link rel="stylesheet" id="formations-css" href="{up}assets/css/formations.css">\n</head>', 1)
    if "assets/js/formations.js" not in page:
        page = page.replace("</body>", f'<script src="{up}assets/js/formations.js" defer></script>\n</body>', 1)
    return page


def update_catalogue(trainings):
    path = os.path.join(ROOT, "training/index.html")
    page = open(path, encoding="utf-8", newline="").read()
    markup = relative(catalogue_a(trainings), 1)
    new = swap_marked(page, "catalogue", markup)
    if new is None:  # first run: the two Elementor sections of the old catalogue (title + grid)
        starts = [m.start() for m in re.finditer(r"<section [^>]*elementor-top-section", page)]
        first = next(i for i, s in enumerate(starts) if "Catalogue de formations" in page[s:starts[i + 1]])
        new = page[:starts[first]] + wrap("catalogue", markup) + page[starts[first + 2]:]
    open(path, "w", encoding="utf-8", newline="").write(with_assets(new, 1))


def update_fiche(t, trainings):
    path = os.path.join(ROOT, f"trainings/{t['slug']}/index.html")
    if not os.path.exists(path):
        return False
    page = open(path, encoding="utf-8", newline="").read()
    markup = relative(fiche(t, trainings), 2)
    new = swap_marked(page, "fiche", markup)
    if new is None:
        a = page.index('<section class="trainings_page_info">')
        b = page.index('<section class="form" id="form-ninja"')
        new = page[:a] + wrap("fiche", markup) + page[b:]
    faq_ld = faq_structured_data(t)
    new = re.sub(r'<script type="application/ld\+json" data-formations-faq>.*?</script>', "", new, flags=re.S)
    new = new.replace("</head>", faq_ld + "\n</head>", 1)
    if 'class="pf-fiche-page' not in new:
        new = re.sub(r'<body class="', '<body class="pf-fiche-page ', new, count=1)
    open(path, "w", encoding="utf-8", newline="").write(with_assets(new, 2))
    return True


def faq_structured_data(t):
    """The page template already describes the Course; only the FAQ is new."""
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq(t)]}
    return f'<script type="application/ld+json" data-formations-faq>{json.dumps(faq_ld, ensure_ascii=False)}</script>'


def main():
    trainings = load_trainings()
    update_catalogue(trainings)
    done = sum(update_fiche(t, trainings) for t in trainings)
    print(f"Formations : catalogue + {done} fiches ({sum(1 for t in trainings if t['content'])} avec programme détaillé)")


if __name__ == "__main__":
    main()
