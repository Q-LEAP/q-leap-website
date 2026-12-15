#!/usr/bin/env python3
"""Section Formations (FR + EN) : catalogue en grille (proposition A) et fiches détaillées.

Lancé par tools/trainings/build.mjs juste après la génération des pages. Il remplace, dans les pages
déjà générées, le bloc catalogue de training/ (en/training/) et le bloc formation de
trainings/<slug>/ (en/trainings/<slug>/) ; tout le reste (header, footer, SEO, formulaire
d'inscription) est celui du site.
Données : content/trainings/*.json (prix, sessions…) + content/training-programmes/<id>.json et
<id>.en.json (programme repris des PDF « Programme détaillé »). Styles et script :
assets/css/formations.css, assets/js/formations.js. Rejouable : les blocs sont repérés par des
commentaires formations:*.
"""
import datetime
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h1_styles  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TODAY = datetime.date.today().isoformat()
SITE = "https://q-leap.eu/"
MAIL = "training@q-leap.eu"
LEVELS = {"Débutant": "debutant", "Intermédiaire": "intermediaire", "Avancé": "avance"}
THEME_TO_DOMAIN = {
    "Certifications en Testing (ISTQB)": "istqb", "Fondamentaux": "istqb",
    "Intelligence Artificielle (IA)": "ia", "Automatisation": "auto",
    "Business Analysis & Ingénierie": "ba", "Méthodologies": "process",
}

# Every visible word, per language. L is the language being built (set in main()).
TEXT = {
    "fr": {
        "months": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
        "months_short": ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
        "weekdays": ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."],
        "levels": {"debutant": "Débutant", "intermediaire": "Intermédiaire", "avance": "Avancé"},
        "domains": [("istqb", "Certifications ISTQB"), ("ia", "IA & tests"), ("auto", "Automatisation"),
                    ("ba", "Analyse métier & exigences"), ("process", "Maturité des tests")],
        "on_request": "Sur demande", "days": "{n} jours", "vat": "HTVA", "exam_included_short": ", examen compris",
        "all_levels": "Tous niveaux", "certified": "Certifiante", "next": "Prochaine session", "more_dates": " · +{n} date{s}",
        "where": "Luxembourg ou à distance", "book": "Réserver",
        "search_label": "Rechercher une formation", "search_ph": "ISTQB, IA, automatisation, Test Manager…", "domain": "Domaine",
        "more_filters": "Plus de filtres", "level": "Niveau", "scheduled": "Date planifiée", "sort": "Trier",
        "sort_next": "Prochaine session", "sort_az": "De A à Z", "sort_price": "Prix croissant", "clear": "Effacer",
        "empty_title": "Aucune formation ne correspond",
        "empty_text": 'Essayez un autre mot, ou <button type="button" class="pf-reset" data-reset>effacez les filtres</button>. Une formation sur mesure ? <a class="pf-link" href="{contact}">Parlons-en</a>.',
        "eyebrow": "Formations certifiantes · Luxembourg & à distance", "cat_title": "Catalogue de formations",
        "cat_lead": "{n} formations en test logiciel, IA et analyse métier, de la première certification ISTQB au niveau avancé.",
        "view": "Affichage", "tab_cards": "Formations", "tab_agenda": "Calendrier",
        "cal_help": "Chaque barre est une session complète, du premier au dernier jour. Cliquez dessus pour vous inscrire : le formulaire s'ouvre avec la date déjà choisie.",
        "register_short": "S'inscrire", "seo_title": "Formations ISTQB et tests logiciels au Luxembourg - Q-Leap", "cal_title": "Calendrier des sessions", "dates": "Les dates", "team": "Session pour mon équipe",
        "prev_month": "Mois précédent", "next_month": "Mois suivant",
        "hybrid": "Hybride : présentiel + e-learning", "onsite_or_live": "Présentiel ou classe virtuelle",
        "faq_price_q": "Combien coûte la formation ?", "faq_price_a": "{price} HTVA par participant{exam}. Pour un groupe ou une session en entreprise, contactez-nous pour un devis.",
        "faq_price_exam": ", examen de certification compris",
        "faq_lang_q": "En quelle langue a lieu la formation ?", "faq_lang_a": "La formation est proposée en {langs}.",
        "lang_names": {"EN": "anglais", "FR": "français", "DE": "allemand"},
        "faq_prereq_q": "Faut-il un prérequis ?",
        "faq_mode_q": "La formation est-elle à distance ou en présentiel ?", "faq_mode_a": "Les sessions planifiées sont proposées en présentiel ou en classe virtuelle (Live Virtual Classroom).",
        "faq_exam_q": "L'examen est-il compris ?", "faq_exam_a": "Oui ({certificate}).",
        "f_duration": "Durée", "f_price": "Prix", "f_format": "Format", "f_langs": "Langues", "f_cert": "Certification",
        "exam_included": "Examen compris", "no_exam": "Sans examen",
        "about": "La formation en bref", "goals": "Ce que vous saurez faire", "audience_prereq": "Public et prérequis",
        "who": "Pour qui ?", "prereq": "Prérequis", "programme": "Programme", "expand_all": "Tout déplier",
        "detail_later": "Détail communiqué à l'inscription.", "points": "{n} points",
        "extra": {"practice": "Pratique et préparation", "exam": "Examen", "trainer": "Votre formateur"},
        "extra_label": "Pratique, examen, formateur", "faq": "Questions fréquentes", "related": "Pour aller plus loin",
        "choose": "Choisir une session", "register": "Je m'inscris",
        "no_date": "Pas de date planifiée pour l'instant. Écrivez-nous pour connaître les prochaines dates.", "ask_date": "Demander une date",
        "prog_pdf": "Programme détaillé (PDF)", "syllabus_pdf": "Syllabus officiel (PDF)", "booking": "Réserver",
        "per_person": "HTVA / participant", "exam_note": "Examen de certification compris",
        "question": "Une question ?", "docs": "Documents", "see_sessions": "Voir les sessions",
    },
    "en": {
        "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
        "months_short": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "levels": {"debutant": "Beginner", "intermediaire": "Intermediate", "avance": "Advanced"},
        "domains": [("istqb", "ISTQB certifications"), ("ia", "AI & testing"), ("auto", "Test automation"),
                    ("ba", "Business analysis & requirements"), ("process", "Test maturity")],
        "on_request": "On request", "days": "{n} days", "vat": "excl. VAT", "exam_included_short": ", exam included",
        "all_levels": "All levels", "certified": "Certification", "next": "Next session", "more_dates": " · +{n} date{s}",
        "where": "Luxembourg or online", "book": "Book",
        "search_label": "Search for a training course", "search_ph": "ISTQB, AI, automation, Test Manager…", "domain": "Topic",
        "more_filters": "More filters", "level": "Level", "scheduled": "Scheduled date", "sort": "Sort",
        "sort_next": "Next session", "sort_az": "A to Z", "sort_price": "Lowest price", "clear": "Clear",
        "empty_title": "No training course matches",
        "empty_text": 'Try another word, or <button type="button" class="pf-reset" data-reset>clear the filters</button>. Need a tailored course? <a class="pf-link" href="{contact}">Let\'s talk</a>.',
        "eyebrow": "Certified training · Luxembourg & online", "cat_title": "Training catalogue",
        "cat_lead": "{n} courses in software testing, AI and business analysis, from your first ISTQB certification to Advanced Level.",
        "view": "View", "tab_cards": "Courses", "tab_agenda": "Calendar",
        "cal_help": "Each bar is a full session, from the first to the last day. Click it to register: the form opens with the date already selected.",
        "register_short": "Register", "seo_title": "ISTQB and software testing training in Luxembourg - Q-Leap", "cal_title": "Session calendar", "dates": "Dates", "team": "Session for my team",
        "prev_month": "Previous month", "next_month": "Next month",
        "hybrid": "Hybrid: classroom + e-learning", "onsite_or_live": "Classroom or virtual class",
        "faq_price_q": "How much does the course cost?", "faq_price_a": "{price} excl. VAT per participant{exam}. For a group or an in-company session, contact us for a quote.",
        "faq_price_exam": ", certification exam included",
        "faq_lang_q": "In which language is the course given?", "faq_lang_a": "The course is available in {langs}.",
        "lang_names": {"EN": "English", "FR": "French", "DE": "German"},
        "faq_prereq_q": "Are there any prerequisites?",
        "faq_mode_q": "Is the course online or in the classroom?", "faq_mode_a": "Scheduled sessions are available in the classroom or as a virtual class (Live Virtual Classroom).",
        "faq_exam_q": "Is the exam included?", "faq_exam_a": "Yes ({certificate}).",
        "f_duration": "Duration", "f_price": "Price", "f_format": "Format", "f_langs": "Languages", "f_cert": "Certification",
        "exam_included": "Exam included", "no_exam": "No exam",
        "about": "The course at a glance", "goals": "What you will be able to do", "audience_prereq": "Audience and prerequisites",
        "who": "Who is it for?", "prereq": "Prerequisites", "programme": "Programme", "expand_all": "Expand all",
        "detail_later": "Details provided on registration.", "points": "{n} topics",
        "extra": {"practice": "Practice and preparation", "exam": "Exam", "trainer": "Your trainer"},
        "extra_label": "Practice, exam, trainer", "faq": "Frequently asked questions", "related": "Going further",
        "choose": "Choose a session", "register": "Register",
        "no_date": "No date scheduled yet. Write to us to find out about the next dates.", "ask_date": "Request a date",
        "prog_pdf": "Detailed programme (PDF)", "syllabus_pdf": "Official syllabus (PDF)", "booking": "Book",
        "per_person": "excl. VAT / participant", "exam_note": "Certification exam included",
        "question": "A question?", "docs": "Documents", "see_sessions": "See the sessions",
    },
}
LANG = "fr"
L = TEXT["fr"]


def prefix():
    return "en/" if LANG == "en" else ""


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
    return f"{value:,}".replace(",", "\u00a0") + "\u00a0€" if value else L["on_request"]


def days(text):
    text = (text or "").strip()
    return L["days"].format(n=text) if text.isdigit() else text


def languages(text):
    for word, code in (("Anglais", "EN"), ("Français", "FR"), ("Allemand", "DE"), ("English", "EN"), ("French", "FR"), ("German", "DE")):
        text = (text or "").replace(word, code)
    return " · ".join(part.strip() for part in text.split(",") if part.strip())


def date_label(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {L['months'][d.month - 1]} {d.year}"


def range_label(start, end):
    a, b = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end or start)
    if a == b:
        return date_label(start)
    if (a.year, a.month) == (b.year, b.month):
        return f"{a.day}–{b.day} {L['months'][a.month - 1]} {a.year}"
    return f"{a.day} {L['months'][a.month - 1]} – {b.day} {L['months'][b.month - 1]} {b.year}"


def format_label(text):
    text = text or ""
    if text.startswith("Hybride"):
        return L["hybrid"]
    return L["onsite_or_live"] if "Onsite" in text or "Live" in text else text


def load_trainings():
    trainings = []
    for path in sorted(glob.glob(os.path.join(ROOT, "content/trainings/*.json"))):
        raw = json.load(open(path, encoding="utf-8"))
        fr = raw["fr"]
        loc = raw.get(LANG) or {}
        if raw.get("status") != "published" or not loc.get("slug"):
            continue
        tid = os.path.basename(path)[:-5]
        filters = fr.get("filters", {})  # the filters are only kept in French: same values for both languages
        levels = [LEVELS[x] for x in filters.get("niveau", []) if x in LEVELS] or ["debutant"]
        domains = sorted({THEME_TO_DOMAIN[t] for t in filters.get("theme", []) if t in THEME_TO_DOMAIN})
        sessions = sorted((s for s in loc.get("sessions") or [] if s.get("start", "") >= TODAY), key=lambda s: s["start"])
        certified = "sans examen" not in (fr.get("certificate") or "").lower()
        content_path = os.path.join(ROOT, "content", "training-programmes", f"{tid}{'.en' if LANG == 'en' else ''}.json")
        content = json.load(open(content_path, encoding="utf-8")) if os.path.exists(content_path) else None
        image = (raw.get("image") or {}).get("card", {}).get("src", "")
        trainings.append({
            "id": tid, "order": raw.get("order", 99), "slug": loc["slug"], "title": strip_tags(loc["title"]),
            "short": short_title(strip_tags(loc["title"])), "desc": strip_tags(loc.get("description")),
            "price": price_number(loc.get("price") or fr.get("price")), "duration": days(loc.get("duration")),
            "languages": languages(loc.get("languages")) or "FR · EN", "certified": certified,
            "certificate": loc.get("certificate") or "", "levels": levels, "domains": domains or ["istqb"],
            "sessions": sessions, "image": "/" + image if image else "",
            "content": content, "programPdf": loc.get("programPdf"), "syllabusPdf": loc.get("syllabusPdf"),
            "seoTitle": loc.get("seoTitle") or loc["title"],
        })
    return sorted(trainings, key=lambda t: t["order"])


def short_title(title):
    """Full name kept (« Niveau Fondation » matters), only the noisy parts trimmed."""
    title = title.replace("CFTL / ISTQB®", "ISTQB® ").replace("ISTQB®  ", "ISTQB® ").replace(" - Automatiser ses tests avec l'IA", "")
    title = re.sub(r" - (Formation certifiante|Building automated tests with AI|ISTQB® certification course).*$", "", title)
    return re.sub(r"\s+[–-]\s+", " – ", title).strip()


def fiche_url(t):
    return f"/{prefix()}trainings/{t['slug']}/"


def site_url(path):
    return "/" + path.lstrip("/")


def contact_url():
    return site_url(f"{prefix()}contact/")


def image_src(path):
    return path


def tags(t, with_domain=True):
    out = []
    if with_domain:
        out.append(f'<span class="pf-tag">{e(dict(L["domains"])[t["domains"][0]])}</span>')
    lv, names = t["levels"], L["levels"]
    label = names[lv[0]] if len(lv) == 1 else L["all_levels"] if len(lv) == 3 else f"{names[lv[0]]} → {names[lv[-1]]}"
    out.append(f'<span class="pf-tag pf-tag--level">{e(label)}</span>')
    if t["certified"]:
        out.append(f'<span class="pf-tag pf-tag--cert">{ICON["cert"]}{L["certified"]}</span>')
    return f'<div class="pf-tags">{"".join(out)}</div>'


def next_session(t):
    if not t["sessions"]:
        return f'<div class="pf-next pf-next--none">{L["next"]}<b>{L["on_request"]}</b></div>'
    s = t["sessions"][0]
    d = datetime.date.fromisoformat(s["start"])
    more = len(t["sessions"]) - 1
    extra = L["more_dates"].format(n=more, s="s" if more > 1 else "") if more else ""
    return f'<div class="pf-next">{L["next"]}<b>{d.day} {L["months_short"][d.month - 1]} {d.year}</b>{extra}</div>'


def data_attrs(t, groups):
    text = " ".join([t["title"], t["desc"], " ".join(dict(L["domains"])[d] for d in t["domains"])])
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
    <ul class="pf-facts"><li>{ICON["clock"]}{e(t["duration"])}</li><li>{ICON["place"]}{L["where"]}</li><li>{ICON["lang"]}{e(t["languages"])}</li></ul>
    <div class="pf-card-foot"><div class="pf-price">{euro(t["price"])}<small>{L["vat"]}{L["exam_included_short"] if t["certified"] else ""}</small></div>{next_session(t)}</div>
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
  <div class="pf-date"><b>{d.day}</b><span>{L["months_short"][d.month - 1]}</span></div>
  <div><h4><a href="{fiche_url(t)}">{e(t["short"])}</a></h4><p>{e(range_label(s["start"], s["end"]))} · {e(t["duration"])} · {e(format_label(s["format"]))} · {euro(t["price"])} {L["vat"]}</p></div>
  <a class="pf-btn pf-btn--ghost" href="{fiche_url(t)}#reserver">{L["book"]}</a>
</div>""")
        blocks.append(f'<section class="pf-month" data-month="{ym}"><h3>{L["months"][m - 1]} {y}</h3>{"".join(rows)}</section>')
    return "".join(blocks)


def toolbar(chips_html, with_more=True):
    return f"""<div class="pf-toolbar">
  <div class="pf-toolbar-row">
    <label class="pf-search">{ICON["search"]}<span class="pf-visually-hidden">{L["search_label"]}</span><input type="search" data-search placeholder="{L["search_ph"]}" autocomplete="off"></label>
    <div class="pf-chips" role="group" aria-label="{L["domain"]}">{chips_html}</div>
  </div>
  <div class="pf-toolbar-row">
    <button type="button" class="pf-chip pf-more-btn" data-more aria-expanded="false">{L["more_filters"]}<span></span></button>
    <div class="pf-toolbar-row pf-extra" style="margin:0">
      <select class="pf-select" data-level aria-label="{L["level"]}"><option value="">{L["all_levels"]}</option>{"".join(f'<option value="{k}">{v}</option>' for k, v in L["levels"].items())}</select>
      <label class="pf-toggle"><input type="checkbox" data-certified>{L["certified"]}</label>
      <label class="pf-toggle"><input type="checkbox" data-scheduled>{L["scheduled"]}</label>
      <select class="pf-select" data-sort aria-label="{L["sort"]}"><option value="next">{L["sort_next"]}</option><option value="az">{L["sort_az"]}</option><option value="price">{L["sort_price"]}</option></select>
    </div>
    <span class="pf-count" data-count aria-live="polite"></span>
    <button type="button" class="pf-reset" data-reset hidden>{L["clear"]}</button>
  </div>
</div>"""


def empty_state():
    return f"""<div class="pf-empty" data-empty hidden><h3>{L["empty_title"]}</h3>
<p>{L["empty_text"].format(contact=contact_url())}</p></div>"""


def catalogue_a(trainings):
    counts = {k: sum(k in t["domains"] for t in trainings) for k, _ in L["domains"]}
    chips = "".join(f'<button type="button" class="pf-chip" data-domain-button="{k}" aria-pressed="false">{e(label)}<span>{counts[k]}</span></button>' for k, label in L["domains"])
    cards = "".join(card(t, t["domains"]) for t in trainings)
    return f"""<section class="pf pf-section" data-catalogue aria-labelledby="pf-cat-title"><div class="pf-wrap">
  <div class="pf-cat-head">
    <div><p class="pf-eyebrow">{e(L["eyebrow"])}</p><h2 class="pf-title" id="pf-cat-title">{L["cat_title"]}</h2>
    <p class="pf-lead">{L["cat_lead"].format(n=len(trainings))}</p></div>
    <div class="pf-tabs" role="tablist" aria-label="{L["view"]}">
      <button type="button" class="pf-tab" role="tab" data-view="cards" aria-controls="pf-view-cards" aria-selected="true">{L["tab_cards"]}</button>
      <button type="button" class="pf-tab" role="tab" data-view="agenda" aria-controls="pf-view-agenda" aria-selected="false">{L["tab_agenda"]}</button>
    </div>
  </div>
  {toolbar(chips)}
  <div id="pf-view-cards" role="tabpanel"><div class="pf-grid" data-list>{cards}</div>{empty_state()}</div>
  <div id="pf-view-agenda" role="tabpanel" hidden><div class="pf-agenda">{agenda(trainings)}</div></div>
</div></section>"""


def calendar(trainings, title=None, single=False):
    title = title or L["cal_title"]
    data = [{"id": t["id"], "title": t["short"], "domain": t["domains"][0], "start": s["start"], "end": s["end"] or s["start"],
             "when": range_label(s["start"], s["end"]), "duration": t["duration"], "format": format_label(s["format"]), "url": fiche_url(t),
             "eventId": s.get("eventId") or "", "price": euro(t["price"]), "page": f"{SITE}{prefix()}trainings/{t['slug']}/"}
            for t in trainings for s in t["sessions"]]
    data.sort(key=lambda x: x["start"])
    if not data:
        return ""
    def item(x):
        name = "" if single else f"<span>{e(x['title'])}</span>"
        return (f'<li class="pf-cal-item" data-cal-item="{x["id"]}"><b>{e(x["when"])} · {e(x["duration"])}</b>{name}<small>{e(x["format"])}</small>'
                f'<div class="pf-cal-actions"><a class="pf-cal-mail" href="#reserver">{L["register_short"]}</a></div></li>')
    fallback = "".join(item(x) for x in data)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    days = "".join(f"<span>{d}</span>" for d in L["weekdays"])
    return f"""<section class="pf-cal{' pf-cal--single' if single else ''}" data-calendar aria-labelledby="pf-cal-title">
  <div class="pf-cal-top"><div><h2 id="pf-cal-title">{e(title)}</h2><p>{e(L["cal_help"])}</p></div>
    <div class="pf-cal-nav"><button type="button" data-cal-prev aria-label="{L["prev_month"]}">‹</button><b data-cal-month aria-live="polite"></b><button type="button" data-cal-next aria-label="{L["next_month"]}">›</button></div></div>
  <div class="pf-cal-head" aria-hidden="true">{days}</div>
  <div class="pf-cal-grid" data-cal-grid></div>
  <ul class="pf-cal-list" data-cal-list>{fallback}</ul>
  <script type="application/json" data-cal-data>{payload}</script>
</section>"""


def faq(t):
    """Questions answered only with facts already published on the page (price, exam, format, prerequisites)."""
    c = t["content"] or {}
    langs = ", ".join(L["lang_names"].get(code.strip(), code.strip()) for code in t["languages"].split("·"))
    items = [
        (L["faq_price_q"], L["faq_price_a"].format(price=euro(t["price"]), exam=L["faq_price_exam"] if t["certified"] else "")),
        (L["faq_lang_q"], L["faq_lang_a"].format(langs=langs)),
    ]
    if c.get("prerequisites"):
        items.insert(1, (L["faq_prereq_q"], c["prerequisites"]))
    if any("Live" in (s["format"] or "") and "Onsite" in (s["format"] or "") for s in t["sessions"]):
        items.insert(1, (L["faq_mode_q"], L["faq_mode_a"]))
    if t["certified"]:
        items.append((L["faq_exam_q"], L["faq_exam_a"].format(certificate=t["certificate"])))
    return items


def fiche(t, trainings):
    c = t["content"] or {}
    facts = [(L["f_duration"], t["duration"]), (L["f_price"], f"{euro(t['price'])} {L['vat']}"), (L["f_format"], L["where"]),
             (L["f_langs"], t["languages"]), (L["f_cert"], L["exam_included"] if t["certified"] else L["no_exam"])]
    facts_bar = "".join(f"<li><dl><dt>{k}</dt><dd>{e(v)}</dd></dl></li>" for k, v in facts)
    sections = []
    intro = c.get("intro") or t["desc"]
    tagline = c.get("tagline")
    sections.append(f'<section aria-labelledby="pf-about"><h2 id="pf-about">{L["about"]}</h2>{f"<p class=pf-intro>{e(tagline)}</p>" if tagline else ""}<p style="margin-top:14px">{e(intro)}</p></section>')
    if t["sessions"]:
        sections.append(calendar([t], L["dates"], single=True))
    if c.get("objectives"):
        lis = "".join(f"<li>{e(o)}</li>" for o in c["objectives"])
        sections.append(f'<section aria-labelledby="pf-goals"><h2 id="pf-goals">{L["goals"]}</h2><ul class="pf-objectives">{lis}</ul></section>')
    if c.get("audience") or c.get("prerequisites"):
        aud = c.get("audience", "")
        if c.get("audienceList"):
            aud += " " + ", ".join(c["audienceList"]) + "."
        sections.append(f"""<section class="pf-two" aria-label="{L["audience_prereq"]}">
  <div class="pf-box"><h3>{L["who"]}</h3><p>{e(aud.strip())}</p></div>
  <div class="pf-box"><h3>{L["prereq"]}</h3><p>{e(c.get("prerequisites", ""))}</p></div></section>""")
    if c.get("modules"):
        det = []
        for i, m in enumerate(c["modules"], 1):
            pts = "".join(f"<li>{e(p)}</li>" for p in m.get("points", []))
            body = f"<ul>{pts}</ul>" if pts else f"<p>{L['detail_later']}</p>"
            meta = m.get("day") or (L["points"].format(n=len(m["points"])) if m.get("points") else "")
            det.append(f'<details{" open" if i == 1 else ""}><summary><i>{i:02d}</i><span>{e(m["title"])}</span><small>{e(meta)}</small></summary><div class="pf-acc-body">{body}</div></details>')
        sections.append(f"""<section aria-labelledby="pf-prog"><div class="pf-acc-head"><h2 id="pf-prog">{L["programme"]}</h2><button type="button" class="pf-acc-toggle" data-acc-toggle>{L["expand_all"]}</button></div>
<div class="pf-acc" data-acc>{"".join(det)}</div></section>""")
    extra = [(k, c.get(k)) for k in ("practice", "exam", "trainer") if c.get(k)]
    if extra:
        names = L["extra"]
        boxes = "".join(f'<div class="pf-box"><h3>{names[k]}</h3><p>{e(v)}</p></div>' for k, v in extra)
        sections.append(f'<section class="pf-two" aria-label="{L["extra_label"]}">{boxes}</section>')
    q = "".join(f'<details><summary><span>{e(a)}</span></summary><div class="pf-acc-body"><p>{e(b)}</p></div></details>' for a, b in faq(t))
    sections.append(f'<section aria-labelledby="pf-faq"><h2 id="pf-faq">{L["faq"]}</h2><div class="pf-acc pf-faq">{q}</div></section>')
    related = [r for r in trainings if r["id"] != t["id"] and set(r["domains"]) & set(t["domains"])][:3]
    if related:
        rel = "".join(f'<a href="{fiche_url(r)}">{tags(r, with_domain=False)}<b>{e(r["short"])}</b><span>{e(r["duration"])} · {euro(r["price"])} {L["vat"]}</span></a>' for r in related)
        sections.append(f'<section aria-labelledby="pf-rel"><h2 id="pf-rel">{L["related"]}</h2><div class="pf-related">{rel}</div></section>')

    if t["sessions"]:
        slots = "".join(f'<li class="pf-slot"><label><input type="radio" name="pf-session" value="{s["start"]}" data-when="{e(range_label(s["start"], s["end"]))}" data-end="{s["end"] or s["start"]}" data-format="{e(format_label(s["format"]))}" data-event="{e(s.get("eventId") or "")}"{" checked" if i == 0 else ""}><span><b>{e(range_label(s["start"], s["end"]))}</b><span>{e(format_label(s["format"]))}</span></span></label></li>' for i, s in enumerate(t["sessions"][:5]))
        slots_html = f'<h3>{L["choose"]}</h3><ul class="pf-slots">{slots}</ul>'
        cta = L["register"]
    else:
        slots_html = f'<p class="pf-book-help" style="border:0;padding:0;margin-top:18px">{e(L["no_date"])}</p>'
        cta = L["ask_date"]
    docs = []
    for label, key in ((L["prog_pdf"], "programPdf"), (L["syllabus_pdf"], "syllabusPdf")):
        if t.get(key):
            docs.append(f'<a class="pf-link" href="{site_url(e(t[key]))}" target="_blank" rel="noopener">{label}</a>')
    aside = f"""<aside class="pf-aside" id="reserver" aria-label="{L["booking"]}">
  <div class="pf-book"><div class="pf-book-price">{euro(t["price"])}<small>{L["per_person"]}</small></div>
    {f'<p class="pf-book-note">{L["exam_note"]}</p>' if t["certified"] else ""}
    {slots_html}
    <a class="pf-btn pf-btn--primary pf-btn--block" href="#form-ninja" data-register data-title="{e(t["short"])}">{cta}</a>
    <a class="pf-btn pf-btn--ghost pf-btn--block" href="{contact_url()}">{L["team"]}</a>
    <p class="pf-book-help">{L["question"]} <a class="pf-link" href="mailto:training@q-leap.eu">training@q-leap.eu</a> · <span class="pf-nowrap">+352 20 21 17</span></p></div>
  {f'<div class="pf-docs"><b>{L["docs"]}</b>{"".join(docs)}</div>' if docs else ""}
</aside>"""
    mobile = f'<div class="pf-mobile-bar"><div class="pf-price">{euro(t["price"])}<small>{e(t["duration"])} · {L["vat"]}</small></div><a class="pf-btn pf-btn--primary" href="#reserver">{L["see_sessions"] if t["sessions"] else L["ask_date"]}</a></div>'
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
    if "assets/css/formations-h1.css" not in page:
        page = page.replace("</head>", f'<link rel="stylesheet" id="formations-h1-css" href="{up}assets/css/formations-h1.css">\n</head>', 1)
    if "assets/js/formations.js" not in page:
        page = page.replace("</body>", f'<script src="{up}assets/js/formations.js" defer></script>\n</body>', 1)
    return page



def one_h1(page):
    """The page title stays the only h1: the theme's footer blocks (« Un projet de formation… »,
    « Nous testons, nous re-testons ») become h2, with their classes, so they look the same."""
    first = page.find("<h1")
    if first < 0:
        return page
    head, rest = page[:first + 3], page[first + 3:]
    rest = re.sub(r"<h1(\s[^>]*)?>(.*?)</h1>", lambda m: f"<h2{m.group(1) or ''} data-formations-h>{m.group(2)}</h2>", rest, flags=re.S)
    return head + rest


def catalogue_seo(page, trainings):
    """Clearer title for the catalogue, and the list of its courses for search engines (not displayed)."""
    page = re.sub(r"<title>[^<]*</title>", f"<title>{e(L['seo_title'])}</title>", page, count=1)
    page = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + e(L["seo_title"]) + m.group(2), page, count=1)
    page = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda m: m.group(1) + e(L["seo_title"]) + m.group(2), page, count=1)
    page = page.replace('"name":"Training - Q-Leap"', '"name":' + json.dumps(L["seo_title"], ensure_ascii=False))
    items = {"@context": "https://schema.org", "@type": "ItemList", "name": L["cat_title"], "numberOfItems": len(trainings),
             "itemListElement": [{"@type": "ListItem", "position": i, "url": f"{SITE}{prefix()}trainings/{t['slug']}/", "name": t["short"]}
                                 for i, t in enumerate(trainings, 1)]}
    tag = f'<script type="application/ld+json" data-formations-list>{json.dumps(items, ensure_ascii=False)}</script>'
    # Replaced in place, so that a rebuild leaves the page unchanged.
    found = re.search(r'<script type="application/ld\+json" data-formations-list>.*?</script>', page, flags=re.S)
    if found:
        return page[:found.start()] + tag + page[found.end():]
    return page.replace("</head>", tag + "\n</head>", 1)


def update_catalogue(trainings):
    depth = 2 if LANG == "en" else 1
    path = os.path.join(ROOT, f"{prefix()}training/index.html")
    page = open(path, encoding="utf-8", newline="").read()
    markup = relative(catalogue_a(trainings), depth)
    new = swap_marked(page, "catalogue", markup)
    if new is None:  # first run: the two Elementor sections of the old catalogue (title + grid)
        starts = [m.start() for m in re.finditer(r"<section [^>]*elementor-top-section", page)]
        heading = "Training catalog" if LANG == "en" else "Catalogue de formations"
        first = next(i for i, s in enumerate(starts) if heading in page[s:starts[i + 1]])
        new = page[:starts[first]] + wrap("catalogue", markup) + page[starts[first + 2]:]
    open(path, "w", encoding="utf-8", newline="").write(with_assets(one_h1(catalogue_seo(new, trainings)), depth))


def update_fiche(t, trainings):
    depth = 3 if LANG == "en" else 2
    path = os.path.join(ROOT, f"{prefix()}trainings/{t['slug']}/index.html")
    if not os.path.exists(path):
        return False
    page = open(path, encoding="utf-8", newline="").read()
    markup = relative(fiche(t, trainings), depth)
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
    open(path, "w", encoding="utf-8", newline="").write(with_assets(one_h1(new), depth))
    return True


def faq_structured_data(t):
    """The page template already describes the Course; only the FAQ is new."""
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq(t)]}
    return f'<script type="application/ld+json" data-formations-faq>{json.dumps(faq_ld, ensure_ascii=False)}</script>'


def main():
    global LANG, L
    for LANG in ("fr", "en"):
        L = TEXT[LANG]
        trainings = load_trainings()
        update_catalogue(trainings)
        done = sum(update_fiche(t, trainings) for t in trainings)
        print(f"Formations {LANG} : catalogue + {done} fiches ({sum(1 for t in trainings if t['content'])} avec programme détaillé)")
    # Footer headings demoted to h2 (one_h1) keep the theme's h1 look.
    fiche = next(t for t in load_trainings() if os.path.exists(os.path.join(ROOT, f"{prefix()}trainings/{t['slug']}/index.html")))
    h1_styles.build(ROOT, ["training/index.html", "en/training/index.html", f"{prefix()}trainings/{fiche['slug']}/index.html"])


if __name__ == "__main__":
    main()
