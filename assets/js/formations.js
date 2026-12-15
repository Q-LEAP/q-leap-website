// Section Formations : filtres du catalogue, vue calendrier, calendrier des fiches, accordéons, inscription.
// The cards are already in the HTML (generated, indexable): the script only shows or hides them,
// and keeps the filters in the address so a filtered view can be shared or linked.
(function () {
  "use strict";

  // Page language: the English pages (en/…) get the English words, everything else stays French.
  const EN = (document.documentElement.lang || "").toLowerCase().startsWith("en");
  const T = EN ? {
    months: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    monthsShort: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    count: (n) => `<b>${n}</b> course${n > 1 ? "s" : ""}`,
    collapseAll: "Collapse all", expandAll: "Expand all",
    icsWhen: (when, format) => `Session of ${when}${format ? ` (${format})` : ""}.`,
    icsLong: (end) => `Session spread until ${end}: only the first day is noted here.`,
    icsConfirm: "Seat to be confirmed: write to training@q-leap.eu to register.",
    icsProgramme: (url) => `Programme: ${url}`,
    icsSummary: (title) => `To be confirmed: ${title} (Q-Leap training)`,
addCalendar: "Add to my calendar",
    askLabel: (prefix, when, duration) => `${prefix}session of ${when}, ${duration}: register`,
    addLabel: (when) => `Add the session of ${when} to my calendar (.ics file)`,
    longSingle: (end) => `Start · until ${end}`, longMulti: (title) => `${title} · start`,
    continued: "↳ session continued", more: "continued →", none: "No session this month.",
    barTitle: "register for this session", chosen: (when) => `Chosen session: ${when}`,
    register: "Register", formTitle: "Registration form", close: "Close",
  } : {
    months: ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"],
    monthsShort: ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    count: (n) => `<b>${n}</b> formation${n > 1 ? "s" : ""}`,
    collapseAll: "Tout replier", expandAll: "Tout déplier",
    icsWhen: (when, format) => `Session du ${when}${format ? ` (${format})` : ""}.`,
    icsLong: (end) => `Session étalée jusqu'au ${end} : seul le premier jour est noté ici.`,
    icsConfirm: "Place à confirmer : écrivez à training@q-leap.eu pour vous inscrire.",
    icsProgramme: (url) => `Programme : ${url}`,
    icsSummary: (title) => `À confirmer : ${title} (formation Q-Leap)`,
addCalendar: "Ajouter à mon agenda",
    askLabel: (prefix, when, duration) => `${prefix}session du ${when}, ${duration} : s'inscrire`,
    addLabel: (when) => `Ajouter la session du ${when} à mon agenda (fichier .ics)`,
    longSingle: (end) => `Début · jusqu'au ${end}`, longMulti: (title) => `${title} · début`,
    continued: "↳ suite de la session", more: "suite →", none: "Pas de session ce mois-ci.",
    barTitle: "s'inscrire à cette session", chosen: (when) => `Session choisie : ${when}`,
    register: "S'inscrire", formTitle: "Formulaire d'inscription", close: "Fermer",
  };

  const normalise = (text) => text.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");

  function initCatalogue(root) {
    const items = [...root.querySelectorAll("[data-item]")];
    const sessions = [...root.querySelectorAll("[data-session]")];
    const months = [...root.querySelectorAll("[data-month]")];
    const search = root.querySelector("[data-search]");
    const domainButtons = [...root.querySelectorAll("[data-domain-button]")];
    const level = root.querySelector("[data-level]");
    const certified = root.querySelector("[data-certified]");
    const scheduled = root.querySelector("[data-scheduled]");
    const sort = root.querySelector("[data-sort]");
    const count = root.querySelector("[data-count]");
    const empty = root.querySelector("[data-empty]");
    const reset = [...root.querySelectorAll("[data-reset]")];
    const list = root.querySelector("[data-list]");
    const moreButton = root.querySelector("[data-more]");
    const extra = root.querySelector(".pf-extra");
    const tabs = [...root.querySelectorAll("[role=tab]")];
    const state = { q: "", domain: "", level: "", cert: false, dated: false, sort: "next", view: "cards" };

    const params = new URLSearchParams(location.search);
    state.q = params.get("q") || "";
    state.domain = params.get("domaine") || "";
    state.level = params.get("niveau") || "";
    state.cert = params.get("certifiante") === "1";
    state.dated = params.get("dates") === "1";
    state.sort = params.get("tri") || "next";
    state.view = params.get("vue") || "cards";

    function matches(element) {
      const data = element.dataset;
      if (state.domain && !data.domains.split(" ").includes(state.domain)) return false;
      if (state.level && !data.levels.split(" ").includes(state.level)) return false;
      if (state.cert && data.cert !== "1") return false;
      if (state.dated && !data.next) return false;
      if (state.q.length >= 2 && !normalise(data.text).includes(normalise(state.q))) return false;
      return true;
    }

    function apply() {
      let shown = 0;
      items.forEach((item) => { const ok = matches(item); item.hidden = !ok; if (ok) shown += 1; });
      const order = {
        next: (a, b) => (a.dataset.next || "9999").localeCompare(b.dataset.next || "9999"),
        az: (a, b) => a.dataset.title.localeCompare(b.dataset.title, "fr"),
        price: (a, b) => Number(a.dataset.price || 1e9) - Number(b.dataset.price || 1e9),
      }[state.sort];
      if (list && order) items.slice().sort(order).forEach((item) => list.appendChild(item));
      const visibleIds = new Set(items.filter((item) => !item.hidden).map((item) => item.dataset.item));
      sessions.forEach((session) => { session.hidden = !visibleIds.has(session.dataset.session); });
      months.forEach((month) => { month.hidden = !month.querySelector("[data-session]:not([hidden])"); });
      if (count) count.innerHTML = T.count(shown);
      if (empty) empty.hidden = shown > 0;
      domainButtons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.domainButton === state.domain)));
      const active = (state.level ? 1 : 0) + (state.cert ? 1 : 0) + (state.dated ? 1 : 0);
      if (moreButton) moreButton.querySelector("span").textContent = active ? ` (${active})` : "";
      reset.forEach((button) => { button.hidden = !(state.q || state.domain || active); });
      tabs.forEach((tab) => {
        const selected = tab.dataset.view === state.view;
        tab.setAttribute("aria-selected", String(selected));
        document.getElementById(tab.getAttribute("aria-controls")).hidden = !selected;
      });
      const next = new URLSearchParams();
      if (state.q) next.set("q", state.q);
      if (state.domain) next.set("domaine", state.domain);
      if (state.level) next.set("niveau", state.level);
      if (state.cert) next.set("certifiante", "1");
      if (state.dated) next.set("dates", "1");
      if (state.sort !== "next") next.set("tri", state.sort);
      if (state.view !== "cards") next.set("vue", state.view);
      history.replaceState(null, "", next.toString() ? `?${next}` : location.pathname);
      root.dispatchEvent(new CustomEvent("pf:filtered"));
    }

    if (search) { search.value = state.q; search.addEventListener("input", () => { state.q = search.value.trim(); apply(); }); }
    domainButtons.forEach((button) => button.addEventListener("click", () => {
      state.domain = state.domain === button.dataset.domainButton ? "" : button.dataset.domainButton;
      apply();
    }));
    if (level) { level.value = state.level; level.addEventListener("change", () => { state.level = level.value; apply(); }); }
    if (certified) { certified.checked = state.cert; certified.addEventListener("change", () => { state.cert = certified.checked; apply(); }); }
    if (scheduled) { scheduled.checked = state.dated; scheduled.addEventListener("change", () => { state.dated = scheduled.checked; apply(); }); }
    if (sort) { sort.value = state.sort; sort.addEventListener("change", () => { state.sort = sort.value; apply(); }); }
    reset.forEach((button) => button.addEventListener("click", () => {
      Object.assign(state, { q: "", domain: "", level: "", cert: false, dated: false });
      if (search) search.value = "";
      if (level) level.value = "";
      if (certified) certified.checked = false;
      if (scheduled) scheduled.checked = false;
      apply();
    }));
    if (moreButton) moreButton.addEventListener("click", () => {
      const open = extra.classList.toggle("is-open");
      moreButton.setAttribute("aria-expanded", String(open));
    });
    tabs.forEach((tab) => tab.addEventListener("click", () => { state.view = tab.dataset.view; apply(); }));
    apply();
  }

  function initAccordions(root) {
    const toggle = root.querySelector("[data-acc-toggle]");
    const group = root.querySelector("[data-acc]");
    if (!toggle || !group) return;
    const all = [...group.querySelectorAll("details")];
    const label = () => { toggle.textContent = all.every((item) => item.open) ? T.collapseAll : T.expandAll; };
    toggle.addEventListener("click", () => { const open = !all.every((item) => item.open); all.forEach((item) => { item.open = open; }); label(); });
    all.forEach((item) => item.addEventListener("toggle", label));
    label();
  }

  // Registration popup: the site's own form (#form-ninja, sent by main.js initForms) shown in a dialog,
  // with the chosen session written in its hidden fields (session id, date, training), like the
  // old « S'inscrire » buttons did. No mail app is opened.
  let modal = null;
  let lastFocus = null;
  function closeRegistration() {
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.documentElement.classList.remove("pf-modal-open");
    if (lastFocus) lastFocus.focus();
  }
  function openRegistration(session) {
    const form = document.getElementById("form-ninja");
    if (!form) return false;
    if (!modal) {
      modal = document.createElement("div");
      modal.className = "pf-modal";
      modal.hidden = true;
      const box = document.createElement("div");
      box.className = "pf-modal-box";
      box.setAttribute("role", "dialog");
      box.setAttribute("aria-modal", "true");
      box.setAttribute("aria-label", T.formTitle);
      const close = document.createElement("button");
      close.type = "button";
      close.className = "pf-modal-close";
      close.setAttribute("aria-label", T.close);
      close.textContent = "×";
      close.addEventListener("click", closeRegistration);
      box.append(close, form);
      modal.append(box);
      document.body.append(modal);
      form.style.display = "block";
      modal.addEventListener("click", (event) => { if (event.target === modal) closeRegistration(); });
      document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeRegistration(); });
    }
    const values = { 16: session ? session.eventId || "" : "", 76: session ? session.when : "", 19: session ? session.title : "" };
    form.querySelectorAll("input[type=hidden]").forEach((input) => {
      const id = (input.name.match(/^nf-field-(\d+)/) || [])[1];
      if (id in values) { input.value = values[id]; input.dispatchEvent(new Event("change", { bubbles: true })); }
    });
    let note = form.querySelector(".pf-form-session");
    if (!note) {
      note = document.createElement("p");
      note.className = "pf-form-session";
      (form.querySelector(".nf-form-wrap") || form).before(note);
    }
    note.hidden = !session;
    note.textContent = session ? T.chosen(session.when) : "";
    lastFocus = document.activeElement;
    modal.hidden = false;
    document.documentElement.classList.add("pf-modal-open");
    const first = form.querySelector("input:not([type=hidden]):not([type=submit]):not(.nf-field-hp)");
    if (first) first.focus({ preventScroll: true });
    return true;
  }

  // Calendar → booking box: the same session is ticked on the right.
  function tick(session) {
    const radio = document.querySelector(`[name=pf-session][value="${session.start}"]`);
    if (radio && !radio.checked) { radio.checked = true; radio.dispatchEvent(new Event("change", { bubbles: true })); }
  }

  function initBooking(root) {
    // Booking box → calendar: ticking a session shows it in the calendar.
    const calendar = root.querySelector("[data-calendar]");
    root.querySelectorAll("[name=pf-session]").forEach((radio) => radio.addEventListener("change", (event) => {
      if (calendar && radio.checked) calendar.dispatchEvent(new CustomEvent("pf:pick", { detail: { start: radio.value, scroll: event.isTrusted } }));
    }));
    const first = root.querySelector("[name=pf-session]:checked");
    if (calendar && first) calendar.dispatchEvent(new CustomEvent("pf:pick", { detail: { start: first.value, scroll: false } }));
    // « Je m'inscris »: the session ticked in the box (none when no date is planned yet).
    root.querySelectorAll("[data-register]").forEach((button) => button.addEventListener("click", (event) => {
      const chosen = root.querySelector("[name=pf-session]:checked");
      const session = chosen ? { when: chosen.dataset.when, eventId: chosen.dataset.event, title: button.dataset.title } : null;
      if (openRegistration(session)) event.preventDefault();
    }));
  }


  // Calendar (training pages): a month grid where each session is ONE continuous bar,
  // from its first to its last day (cut only at the end of a week row or of the month, with « suite »).
  // A session is what people book, not a day: one bar, one label, one registration per session.
  // Sessions spread over more than a week (hybrid) get a single start marker: the data only has start
  // and end, the days in between are unknown, so nothing is drawn there.
  // Past sessions are dropped here, at load, so a static page never offers a session that is over.
  const MONTH_NAMES = T.months;
  const MONTH_SHORT = T.monthsShort;
  const pad = (number) => String(number).padStart(2, "0");
  const isoDay = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  const todayIso = isoDay(new Date());
  const LONG_SESSION_DAYS = 7;

  function shortRange(start, end) {
    const a = new Date(`${start}T12:00:00`);
    const b = new Date(`${end}T12:00:00`);
    if (start === end) return `${a.getDate()} ${MONTH_SHORT[a.getMonth()]}`;
    if (a.getMonth() === b.getMonth()) return `${a.getDate()}–${b.getDate()} ${MONTH_SHORT[a.getMonth()]}`;
    return `${a.getDate()} ${MONTH_SHORT[a.getMonth()]} – ${b.getDate()} ${MONTH_SHORT[b.getMonth()]}`;
  }

  // « Ajouter à mon agenda »: a small .ics file built in the browser (no server, works from file://).
  // The event is clearly marked « à confirmer »: adding it to a calendar does not book anything.
  // A spread-out (hybrid) session only gets its first day: the days in between are not in the data.
  const icsText = (text) => String(text).replace(/\\/g, "\\\\").replace(/;/g, "\;").replace(/,/g, "\\,").replace(/\n/g, "\\n");
  const icsDate = (iso) => iso.replace(/-/g, "");
  // RFC 5545: lines of at most 75 bytes (UTF-8), continued with a leading space.
  function icsFold(line) {
    const encoder = new TextEncoder();
    const parts = [];
    let chunk = "";
    for (const character of line) {
      if (encoder.encode(chunk + character).length > (parts.length ? 74 : 75)) { parts.push(chunk); chunk = ""; }
      chunk += character;
    }
    parts.push(chunk);
    return parts.join("\r\n ");
  }
  let hostedDownloads = null;
  if (window.claude && typeof window.claude.use === "function") {
    window.claude.use("downloads").then((namespace) => { hostedDownloads = namespace; }).catch(() => {});
  }
  function downloadIcs(session) {
    const long = (new Date(`${session.end}T12:00:00`) - new Date(`${session.start}T12:00:00`)) / 864e5 > LONG_SESSION_DAYS;
    const lastDay = new Date(`${long ? session.start : session.end}T12:00:00`);
    lastDay.setDate(lastDay.getDate() + 1);
    const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
    const description = [
      T.icsWhen(session.when, session.format),
      long ? T.icsLong(session.when.split("–").pop().trim()) : "",
      T.icsConfirm,
      session.page ? T.icsProgramme(session.page) : "",
    ].filter(Boolean).join("\n");
    const lines = [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Q-Leap//Formations//FR", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
      "BEGIN:VEVENT",
      `UID:${icsDate(session.start)}-${session.id || "formation"}@q-leap.eu`,
      `DTSTAMP:${stamp}`,
      `DTSTART;VALUE=DATE:${icsDate(session.start)}`,
      `DTEND;VALUE=DATE:${isoDay(lastDay).replace(/-/g, "")}`,
      `SUMMARY:${icsText(T.icsSummary(session.title))}`,
      `DESCRIPTION:${icsText(description)}`,
      session.page ? `URL:${session.page}` : "",
      "TRANSP:TRANSPARENT",
      "END:VEVENT", "END:VCALENDAR",
    ].filter(Boolean).map(icsFold);
    const text = `${lines.join("\r\n")}\r\n`;
    const filename = `q-leap-${session.id || "formation"}-${session.start}.ics`;
    // Hosted as a claude.ai page, plain downloads are refused: go through the page's downloads capability.
    if (hostedDownloads) {
      hostedDownloads.save({ filename, data: text }).catch(() => {});
      return;
    }
    const blob = new Blob([text], { type: "text/calendar;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  function initCalendar(calendar) {
    const all = JSON.parse(calendar.querySelector("[data-cal-data]").textContent).filter((session) => session.end >= todayIso);
    all.forEach((session, index) => {
      session.key = String(index);
      session.long = (new Date(`${session.end}T12:00:00`) - new Date(`${session.start}T12:00:00`)) / 864e5 > LONG_SESSION_DAYS;
      session.drawnEnd = session.long ? session.start : session.end;
    });
    const grid = calendar.querySelector("[data-cal-grid]");
    const list = calendar.querySelector("[data-cal-list]");
    const monthLabel = calendar.querySelector("[data-cal-month]");
    const previous = calendar.querySelector("[data-cal-prev]");
    const next = calendar.querySelector("[data-cal-next]");
    const single = calendar.classList.contains("pf-cal--single");
    const catalogue = calendar.closest("[data-catalogue]");
    let visibleIds = null;
    const shown = () => all.filter((session) => !visibleIds || visibleIds.has(session.id));
    const firstMonth = todayIso.slice(0, 7);
    let current = shown().length ? shown()[0].start.slice(0, 7) : firstMonth;

    function element(tag, className, text) {
      const node = document.createElement(tag);
      if (className) node.className = className;
      if (text) node.textContent = text;
      return node;
    }

    function listItem(session) {
      const item = element("li", "pf-cal-item");
      item.dataset.sid = session.key;
      item.append(element("b", "", `${session.when} · ${session.duration}`));
      if (!single) item.append(element("span", "", session.title));
      item.append(element("small", "", session.format));
      const actions = element("div", "pf-cal-actions");
      const mail = element("a", "pf-cal-mail", T.register);
      mail.href = "#reserver";
      mail.addEventListener("click", (event) => { tick(session); if (openRegistration(session)) event.preventDefault(); });
      mail.setAttribute("aria-label", T.askLabel(single ? "" : `${session.title}, `, session.when, session.duration));
      const agenda = element("button", "pf-cal-ics", T.addCalendar);
      agenda.type = "button";
      agenda.setAttribute("aria-label", T.addLabel(session.when));
      agenda.addEventListener("click", () => downloadIcs(session));
      actions.append(mail, agenda);
      item.append(actions);
      return item;
    }

    function barLabel(session, isStart) {
      if (session.long) return single ? T.longSingle(shortRange(session.end, session.end)) : T.longMulti(session.title);
      if (!isStart) return single ? T.continued : `↳ ${session.title}`;
      return single ? `${shortRange(session.start, session.end)} · ${session.duration}` : session.title;
    }

    function week(days, sessions) {
      const row = element("div", "pf-cal-week");
      days.forEach((iso, column) => {
        const cell = element("div", `pf-cal-day${iso ? "" : " is-empty"}${iso && iso < todayIso ? " is-past" : ""}${iso === todayIso ? " is-today" : ""}`);
        cell.style.gridColumn = String(column + 1);
        if (iso) cell.append(element("span", "pf-cal-num", String(Number(iso.slice(8)))));
        row.append(cell);
      });
      const first = days.find(Boolean);
      const last = [...days].reverse().find(Boolean);
      const lanes = [];
      sessions
        .filter((session) => session.start <= last && session.drawnEnd >= first)
        .sort((a, b) => a.start.localeCompare(b.start) || b.drawnEnd.localeCompare(a.drawnEnd))
        .forEach((session) => {
          const from = session.start > first ? session.start : first;
          const to = session.drawnEnd < last ? session.drawnEnd : last;
          const startColumn = days.indexOf(from);
          const endColumn = days.indexOf(to);
          let lane = lanes.findIndex((busyUntil) => busyUntil < startColumn);
          if (lane < 0) lane = lanes.length;
          lanes[lane] = endColumn;
          const isStart = from === session.start;
          const isEnd = to === session.drawnEnd;
          const bar = element("a", `pf-cal-bar pf-c-${session.domain}${isStart ? " is-start" : ""}${isEnd ? " is-end" : ""}${session.long ? " is-long" : ""}`);
          bar.href = "#reserver";
          bar.addEventListener("click", (event) => { tick(session); if (openRegistration(session)) event.preventDefault(); });
          bar.dataset.sid = session.key;
          // The list under the grid carries the accessible link; the bar is the mouse shortcut to the same registration.
          bar.setAttribute("aria-hidden", "true");
          bar.tabIndex = -1;
          bar.title = `${session.title} · ${session.when} · ${session.duration} · ${T.barTitle}`;
          bar.style.gridColumn = `${startColumn + 1} / ${endColumn + 2}`;
          bar.style.gridRow = String(lane + 2);
          bar.append(element("span", "", barLabel(session, isStart)));
          if (!isEnd && !session.long) bar.append(element("i", "", T.more));
          row.append(bar);
        });
      row.style.setProperty("--lanes", String(Math.max(1, lanes.length)));
      return row;
    }

    function shift(months) {
      const [year, month] = current.split("-").map(Number);
      const date = new Date(year, month - 1 + months, 1);
      return `${date.getFullYear()}-${pad(date.getMonth() + 1)}`;
    }

    function render() {
      const sessions = shown();
      const [year, month] = current.split("-").map(Number);
      const total = new Date(year, month, 0).getDate();
      const firstIso = `${current}-01`;
      const lastIso = `${current}-${pad(total)}`;
      const inMonth = sessions.filter((session) => session.start <= lastIso && session.drawnEnd >= firstIso);
      monthLabel.textContent = `${MONTH_NAMES[month - 1]} ${year}`;
      const cells = Array((new Date(year, month - 1, 1).getDay() + 6) % 7).fill(null);
      for (let day = 1; day <= total; day += 1) cells.push(`${current}-${pad(day)}`);
      while (cells.length % 7) cells.push(null);
      const weeks = [];
      for (let index = 0; index < cells.length; index += 7) weeks.push(week(cells.slice(index, index + 7), inMonth));
      grid.replaceChildren(...weeks);
      list.replaceChildren(...(inMonth.length ? inMonth.map(listItem) : [element("li", "pf-cal-none", T.none)]));
      const lastMonth = sessions.length ? sessions[sessions.length - 1].start.slice(0, 7) : firstMonth;
      previous.disabled = current <= firstMonth;
      next.disabled = current >= lastMonth;
      if (picked) calendar.querySelectorAll(`[data-sid="${picked}"]`).forEach((node) => node.classList.add("is-picked"));
    }

    // The session ticked in the booking box (training page): the calendar opens its month and marks it.
    let picked = null;
    function pick(start, scroll) {
      const session = all.find((item) => item.start === start);
      if (!session) return;
      picked = session.key;
      current = session.start.slice(0, 7);
      render();
      if (scroll) {
        const box = calendar.getBoundingClientRect();
        if (box.top < 0 || box.top > window.innerHeight * 0.6) calendar.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }
    calendar.addEventListener("pf:pick", (event) => pick(event.detail.start, event.detail.scroll));

    // Pointing at a bar or a list entry lights up the whole session, in the grid and in the list.
    function highlight(event) {
      const target = event.target.closest("[data-sid]");
      calendar.querySelectorAll(".is-hot").forEach((node) => node.classList.remove("is-hot"));
      if (target && event.type !== "mouseleave") calendar.querySelectorAll(`[data-sid="${target.dataset.sid}"]`).forEach((node) => node.classList.add("is-hot"));
    }
    calendar.addEventListener("mouseover", highlight);
    calendar.addEventListener("focusin", highlight);
    calendar.addEventListener("mouseleave", highlight);

    previous.addEventListener("click", () => { current = shift(-1); render(); });
    next.addEventListener("click", () => { current = shift(1); render(); });
    if (catalogue) catalogue.addEventListener("pf:filtered", () => {
      visibleIds = new Set([...catalogue.querySelectorAll("[data-item]")].filter((item) => !item.hidden).map((item) => item.dataset.item));
      const sessions = shown();
      if (sessions.length && !sessions.some((session) => session.start.slice(0, 7) === current)) current = sessions[0].start.slice(0, 7);
      render();
    });
    render();
  }

  // The « prochaines sessions » strip is printed at build time: hide what is already over.
  document.querySelectorAll("[data-up-end]").forEach((link) => { if (link.dataset.upEnd < todayIso) link.hidden = true; });
  document.querySelectorAll("[data-calendar]").forEach(initCalendar);
  document.querySelectorAll("[data-catalogue]").forEach(initCatalogue);
  document.querySelectorAll("[data-fiche]").forEach((root) => { initAccordions(root); initBooking(root); });
})();
