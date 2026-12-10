"use strict";
// The switcher: search first, read on selection, Enter goes back into the session (spec A14, C12).

const $ = (id) => document.getElementById(id);
const S = {
  api: null, ov: null, byKey: new Map(), accountIndex: new Map(),
  query: "", results: null, active: null, shown: null, open: {},
  expanded: new Set(), generation: -1, settings: {},
};

// ---------- start ----------

window.addEventListener("pywebviewready", async () => {
  S.api = window.pywebview.api;
  wireResizer();
  await loadOverview();
  if (!S.ov.sessions.length) $("list-status").textContent = t("list.indexing");
  const first = await S.api.refresh();
  if (first.changed) await loadOverview();
  setInterval(poll, 2000);
  poll();
});

async function loadOverview() {
  S.ov = await S.api.overview();
  S.settings = S.ov.settings;
  S.generation = S.ov.generation;
  S.byKey = new Map(S.ov.sessions.map((s) => [s.key, s]));
  S.accountIndex = new Map(S.ov.accounts.map((a, i) => [a.uuid, i]));
  applySettings();
  if (!S.expanded.size) S.ov.tree.forEach((f) => S.expanded.add(f.path));
  if (S.query) S.results = await S.api.search(S.query);
  renderList();
  if (S.shown && !S.byKey.has(S.shown)) showEmpty();
}

function applySettings() {
  setLanguage(S.settings.lang);
  const theme = S.settings.theme;
  if (theme === "system") document.documentElement.removeAttribute("data-theme");
  else document.documentElement.dataset.theme = theme;
  for (const e of document.querySelectorAll("[data-t]")) e.textContent = t(e.dataset.t);
  $("q").placeholder = t("search.placeholder");
  $("note").placeholder = t("card.notePlaceholder");
  $("settings-btn").setAttribute("aria-label", t("action.settings"));
  $("settings-btn").title = t("action.settings");
  $("resizer").setAttribute("aria-label", t("resize.label"));
  $("minimap").setAttribute("aria-label", t("jump.map"));
  for (const [id, key] of [["j-start", "jump.start"], ["j-prev", "jump.prev"], ["j-next", "jump.next"], ["j-end", "jump.end"]]) {
    $(id).setAttribute("aria-label", t(key));
    $(id).title = t(key);
  }
  $("resizer").title = t("resize.label");
  setFinderWidth(S.settings.finder_width);
  fillFilters();
  if (!S.shown) showEmpty();
}

// The session list keeps the width the user drags it to; null goes back to the default layout.
const FINDER_MIN = 240, FINDER_MAX = 640;
function setFinderWidth(px) {
  const root = document.documentElement.style;
  const r = $("resizer");
  if (px == null) { root.removeProperty("--finder-w"); r.removeAttribute("aria-valuenow"); return; }
  px = Math.round(Math.min(FINDER_MAX, Math.max(FINDER_MIN, px)));
  root.setProperty("--finder-w", px + "px");
  r.setAttribute("aria-valuenow", String(px));
  return px;
}

function saveFinderWidth(px) {
  S.settings.finder_width = px;
  S.api.set_setting("finder_width", px);
}

function wireResizer() {
  const r = $("resizer");
  r.setAttribute("aria-valuemin", String(FINDER_MIN));
  r.setAttribute("aria-valuemax", String(FINDER_MAX));
  const finder = r.parentElement;
  let last = null;
  r.addEventListener("pointerdown", (e) => {
    r.setPointerCapture(e.pointerId);
    r.classList.add("dragging");
    const left = finder.getBoundingClientRect().left;
    const move = (ev) => { last = setFinderWidth(ev.clientX - left); };
    const up = () => {
      r.removeEventListener("pointermove", move);
      r.classList.remove("dragging");
      if (last != null) saveFinderWidth(last);
    };
    r.addEventListener("pointermove", move);
    r.addEventListener("pointerup", up, { once: true });
    r.addEventListener("pointercancel", up, { once: true });
    e.preventDefault();
  });
  r.addEventListener("dblclick", () => { setFinderWidth(null); saveFinderWidth(null); });
  r.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -16, ArrowRight: 16 }[e.key];
    if (!step) return;
    e.preventDefault();
    saveFinderWidth(setFinderWidth(finder.getBoundingClientRect().width + step));
  });
}

function fillFilters() {
  const acc = $("f-account"), keep = acc.value;
  acc.replaceChildren(new Option(t("filter.allAccounts"), ""));
  for (const a of S.ov.accounts) acc.appendChild(new Option(a.label, a.uuid));
  acc.value = keep;
  $("account-field").hidden = !S.ov.multi_account;   // A10: one account, no account UI
  fillLegend();
  const per = $("f-period"), keepP = per.value || "all";
  per.replaceChildren(...["all", "day", "week", "month"].map((p) => new Option(t("period." + p), p)));
  per.value = keepP;
}

// Legend of the account colours (dots, folder bars): each name filters like the menu, a second click clears.
function fillLegend() {
  const box = $("legend"), acc = $("f-account");
  box.hidden = !S.ov.multi_account;
  box.setAttribute("aria-label", t("filter.account"));
  box.replaceChildren(...S.ov.accounts.map((a) => {
    const b = el("button", "legend-item");
    b.type = "button";
    const dot = el("span", "dot");
    dot.style.background = accountColor(a.uuid);
    b.append(dot, el("span", "", a.label));
    b.title = a.label;
    b.setAttribute("aria-pressed", String(acc.value === a.uuid));
    b.addEventListener("click", () => { acc.value = acc.value === a.uuid ? "" : a.uuid; fillLegend(); renderList(); });
    return b;
  }));
}
$("f-account").addEventListener("change", fillLegend);

// ---------- filters and list ----------

const PERIOD = { day: 864e5, week: 6048e5, month: 2592e6 };

function passes(s) {
  const acc = $("f-account").value, per = $("f-period").value;
  if (acc && s.account !== acc && !s.accounts.includes(acc)) return false;
  if (PERIOD[per] && (!s.ended || Date.now() - new Date(s.ended) > PERIOD[per])) return false;
  if ($("f-open").checked && !S.open[s.id]) return false;
  if ($("f-fav").checked && !s.favorite) return false;
  return true;
}

function accountColor(uuid) {
  const i = S.accountIndex.get(uuid);
  return i === undefined ? "var(--line)" : `var(--a${i % 6})`;
}

function accountLabel(uuid) {
  const a = S.ov.accounts.find((x) => x.uuid === uuid);
  return a ? a.label : "";
}

function shortPath(p) {
  if (!p) return t("unknownProject");
  return p === S.ov.home ? "~" : p.startsWith(S.ov.home + "/") ? "~" + p.slice(S.ov.home.length) : p;
}

// The favourite mark: the same drawn star as the reader's button, labelled for screen readers.
function starIcon() {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 20 20");
  svg.setAttribute("class", "star");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", t("filter.favorites"));
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", "m10 2.8 2.2 4.6 5 .7-3.6 3.5.9 5-4.5-2.4-4.5 2.4.9-5L2.8 8.1l5-.7Z");
  path.setAttribute("fill", "currentColor");
  svg.appendChild(path);
  return svg;
}

function sessionRow(s, extra) {
  const row = el("div", "session-row");
  row.appendChild(el("span", "title", s.title));
  row.appendChild(el("span", "when", relTime(s.ended)));
  const sub = el("span", "sub");
  if (S.ov.multi_account && s.account) {
    const dot = el("span", "dot");
    dot.style.background = accountColor(s.account);
    dot.title = accountLabel(s.account);
    sub.appendChild(dot);
  }
  const state = S.open[s.id];
  if (state) { row.classList.add("is-open"); sub.appendChild(el("span", "live " + state, t("state." + state))); }
  if (s.favorite) sub.appendChild(starIcon());
  if (extra && extra.path) sub.appendChild(el("span", "path", shortPath(s.project)));
  else if (s.branch) sub.appendChild(el("span", "path", s.branch));
  row.appendChild(sub);
  if (extra && extra.snippet) {
    const sn = el("span", "snippet");
    for (const [text, hit] of extra.snippet) sn.appendChild(hit ? el("mark", "", text) : document.createTextNode(text));
    row.appendChild(sn);
  }
  return row;
}

function renderList() {
  const list = $("list");
  list.replaceChildren();
  list.removeAttribute("role");
  if (S.query) renderResults(list); else renderTree(list);
  const rows = visibleRows();
  if (!rows.some((r) => r.id === S.active)) S.active = null;
  markActive();
}

function renderResults(list) {
  const hits = (S.results || []).filter((r) => S.byKey.has(r.key) && passes(S.byKey.get(r.key)));
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", t("search.label"));
  $("list-status").textContent = hits.length ? t(hits.length === 1 ? "list.result" : "list.results", { n: hits.length }) : t("list.noResults", { q: S.query });
  for (const r of hits) {
    const s = S.byKey.get(r.key);
    const opt = el("div", "result");
    opt.id = "row-" + r.key;
    opt.setAttribute("role", "option");
    opt.dataset.key = r.key;
    opt.dataset.uuid = r.uuid || "";
    opt.appendChild(sessionRow(s, { path: true, snippet: r.snippet }));
    list.appendChild(opt);
  }
}

function folderVisible(f) {
  return f.sessions.some((k) => S.byKey.has(k) && passes(S.byKey.get(k))) || f.children.some(folderVisible);
}

function renderTree(list) {
  const total = S.ov.sessions.filter(passes).length;
  $("list-status").textContent = S.ov.sessions.length ? t(total === 1 ? "list.result" : "list.results", { n: total }) : t("list.empty");
  const tree = el("ul", "tree");
  tree.setAttribute("role", "tree");
  tree.setAttribute("aria-label", t("list.projects"));
  for (const f of S.ov.tree) if (folderVisible(f)) tree.appendChild(folderItem(f, 1));
  list.appendChild(tree);
}

function folderItem(f, level) {
  const li = el("li");
  li.setAttribute("role", "treeitem");
  li.setAttribute("aria-level", level);
  const open = S.expanded.has(f.path);
  li.setAttribute("aria-expanded", String(open));
  li.id = "row-folder-" + encodeURIComponent(f.path);
  li.dataset.folder = f.path;
  const row = el("div", "folder-row");
  const chev = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  chev.setAttribute("viewBox", "0 0 12 12");
  chev.setAttribute("class", "chev");
  chev.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", "M4 2l4 4-4 4");
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", "1.6");
  chev.appendChild(path);
  row.appendChild(chev);
  row.appendChild(el("span", "", f.path ? f.label : t("unknownProject")));
  const count = countSessions(f);
  row.appendChild(el("span", "count", String(count)));
  if (S.ov.multi_account && f.accounts.length) {
    const mix = el("span", "mix");
    const total = f.accounts.reduce((n, [, c]) => n + c, 0);
    for (const [uuid, c] of f.accounts) {
      const part = el("span");
      part.style.width = (100 * c / total) + "%";
      part.style.background = accountColor(uuid);
      part.title = (accountLabel(uuid) || "?") + " : " + c;
      mix.appendChild(part);
    }
    row.appendChild(mix);
  }
  row.addEventListener("click", () => toggleFolder(f.path));
  li.appendChild(row);
  if (open) {
    const group = el("ul");
    group.setAttribute("role", "group");
    for (const c of f.children) if (folderVisible(c)) group.appendChild(folderItem(c, level + 1));
    for (const k of f.sessions) {
      const s = S.byKey.get(k);
      if (!s || !passes(s)) continue;
      const item = el("li");
      item.setAttribute("role", "treeitem");
      item.setAttribute("aria-level", level + 1);
      item.id = "row-" + k;
      item.dataset.key = k;
      item.appendChild(sessionRow(s));
      group.appendChild(item);
    }
    li.appendChild(group);
  }
  return li;
}

function countSessions(f) {
  return f.sessions.filter((k) => S.byKey.has(k) && passes(S.byKey.get(k))).length + f.children.reduce((n, c) => n + countSessions(c), 0);
}

function toggleFolder(path, force) {
  const open = force === undefined ? !S.expanded.has(path) : force;
  if (open) S.expanded.add(path); else S.expanded.delete(path);
  const keep = S.active;
  renderList();
  S.active = keep;
  markActive();
}

// ---------- keyboard selection (focus stays in the search field) ----------

function visibleRows() {
  return [...$("list").querySelectorAll("[role=option], [role=treeitem]")];
}

function markActive() {
  for (const r of $("list").querySelectorAll("[aria-selected=true]")) r.setAttribute("aria-selected", "false");
  const row = S.active && document.getElementById(S.active);
  if (row) {
    row.setAttribute("aria-selected", "true");
    $("q").setAttribute("aria-activedescendant", S.active);
    (row.querySelector(".session-row, .folder-row") || row).scrollIntoView({ block: "nearest" });
  } else {
    $("q").removeAttribute("aria-activedescendant");
  }
}

let showTimer = null;
function setActive(row) {
  if (!row) return;
  S.active = row.id;
  markActive();
  if (row.dataset.key) {
    clearTimeout(showTimer);
    showTimer = setTimeout(() => showSession(row.dataset.key, row.dataset.uuid), 120);   // A14: selecting shows
  }
}

function move(delta) {
  const rows = visibleRows();
  if (!rows.length) return;
  const i = rows.findIndex((r) => r.id === S.active);
  setActive(rows[Math.max(0, Math.min(rows.length - 1, i < 0 ? 0 : i + delta))]);
}

function listKeys(e) {
  const row = S.active && document.getElementById(S.active);
  if (e.key === "ArrowDown") { move(1); e.preventDefault(); }
  else if (e.key === "ArrowUp") { move(-1); e.preventDefault(); }
  else if (e.key === "Enter" && row) {
    e.preventDefault();
    if (row.dataset.key) resume(row.dataset.key); else toggleFolder(row.dataset.folder);   // A14: Enter goes back in
  } else if (e.key === "ArrowRight" && row && row.dataset.folder !== undefined && e.target !== $("q")) {
    toggleFolder(row.dataset.folder, true);
  } else if (e.key === "ArrowLeft" && row && e.target !== $("q")) {
    if (row.dataset.folder !== undefined && S.expanded.has(row.dataset.folder)) toggleFolder(row.dataset.folder, false);
    else { const parent = row.parentElement.closest("[role=treeitem]"); if (parent) setActive(parent); }
  }
}

$("list").tabIndex = 0;
$("list").addEventListener("keydown", listKeys);
$("q").addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("q").value) { $("q").value = ""; onQuery(); e.preventDefault(); return; }
  listKeys(e);
});
$("list").addEventListener("click", (e) => {
  const row = e.target.closest("[role=option], [role=treeitem]");
  if (row && row.dataset.key) setActive(row);
  else if (row) { S.active = row.id; markActive(); }
});
$("list").addEventListener("dblclick", (e) => {
  const row = e.target.closest("[data-key]");
  if (row) resume(row.dataset.key);
});

let queryTimer = null;
function onQuery() {
  clearTimeout(queryTimer);
  queryTimer = setTimeout(async () => {
    S.query = $("q").value.trim();
    S.results = S.query ? await S.api.search(S.query) : null;
    S.active = null;
    renderList();
    if (S.query) move(0);
  }, 120);
}
$("q").addEventListener("input", onQuery);
for (const id of ["f-account", "f-period", "f-open", "f-fav"]) $(id).addEventListener("change", renderList);

// ---------- reader ----------

function showEmpty() {
  S.shown = null;
  $("reader-head").hidden = true;
  $("findbar").hidden = true;
  $("card").hidden = true;
  $("conversation").replaceChildren();
  buildMinimap([]);
  const box = $("reader-empty");
  box.hidden = false;
  box.replaceChildren(el("h1", "", t("reader.pick")));
  const dl = el("dl");
  for (const [keys, label] of [[["↑", "↓"], "keys.choose"], [["Enter"], "keys.resume"],
                               [["Ctrl", "K"], "keys.search"], [["Ctrl", "F"], "keys.find"]]) {
    const dt = el("dt");
    keys.forEach((k) => dt.appendChild(el("kbd", "", k)));
    dl.appendChild(dt);
    dl.appendChild(el("dd", "", t(label)));
  }
  box.appendChild(dl);
}

async function showSession(key, targetUuid) {
  const req = (S.req = (S.req || 0) + 1);
  const data = await S.api.session(key);
  if (!data || req !== S.req) return;   // the user already moved to another session
  S.shown = key;
  const s = data.summary;
  $("reader-empty").hidden = true;
  $("reader-head").hidden = false;
  $("r-title").textContent = s.title;
  fillMeta(s);
  updateResumeLabel();
  fillDestination(key, req);
  const fav = $("b-fav");
  fav.setAttribute("aria-pressed", String(s.favorite));
  fav.setAttribute("aria-label", t(s.favorite ? "action.unfavorite" : "action.favorite"));
  fav.title = fav.getAttribute("aria-label");
  $("b-folder").disabled = !s.project;
  fillCard(data);
  const conv = $("conversation");
  const ctx = { api: S.api, key, agent: null, target: targetUuid,   // a search hit is shown whole
                tools: S.settings.show_tools, thinking: S.settings.show_thinking };
  const at = targetUuid ? data.items.findIndex((it) => it.uuid === targetUuid) : -1;
  renderItems(conv, data.items, ctx, at);
  buildMinimap(data.items);
  const unattached = data.agents.filter((a) => !a.attached);
  if (unattached.length) {
    conv.appendChild(el("h2", "sep", t("agent.unattached")));
    for (const a of unattached) {
      conv.appendChild(el("p", "", [a.type, a.description].filter(Boolean).join(" — ")));
      conv.appendChild(agentToggle(a.id, ctx));
    }
  }
  const target = targetUuid && conv.querySelector(`[data-uuid="${CSS.escape(targetUuid)}"]`);
  if (target) { target.classList.add("target"); target.scrollIntoView({ block: "center" }); }
  else $("reader").scrollTop = 0;
  if (!$("findbar").hidden) { conv._renderAll(); runFind(); }
}

function fillMeta(s) {
  const meta = $("r-meta");
  meta.replaceChildren();
  const add = (text, node, cls = "") => { const sp = el("span", cls, text); if (node) sp.prepend(node); meta.appendChild(sp); };
  add(shortPath(s.project));
  add(relTime(s.ended));
  if (s.branch) add(s.branch, null, "ref branch");
  if (S.ov.multi_account && s.account) {
    const dot = el("span", "dot");
    dot.style.background = accountColor(s.account);
    add(accountLabel(s.account), dot, "ref");
  }
  const state = S.open[s.id];
  if (state) { const sp = el("span", "live " + state, t("state." + state)); meta.appendChild(sp); }
  const prs = s.prs.filter((p) => SAFE_HREF.test(p.url));   // the core filters too (R3)
  const pr = prs[prs.length - 1];   // the latest; the card lists them all
  if (pr) {
    const sp = el("span", "ref");
    const a = el("a", "", "PR #" + (pr.number || "?"));
    a.href = pr.url;
    sp.appendChild(a);
    if (prs.length > 1) sp.appendChild(document.createTextNode("+" + (prs.length - 1)));
    meta.appendChild(sp);
  }
}

// Says where Enter will take the user before they press it: terminal and account.
async function fillDestination(key, req) {
  const dest = $("r-dest");
  dest.textContent = "";
  const opts = await S.api.resume_options(key).catch(() => null);   // only a hint: fail quietly
  if (!opts || req !== S.req) return;
  const term = (opts.terminals.find((x) => x.id === opts.terminal) || {}).name;
  const conf = (opts.configs.find((c) => c.path === opts.config) || {}).label;
  dest.textContent = [term, S.ov.multi_account ? conf : null].filter(Boolean).join(" · ");
}

function updateResumeLabel() {
  if (!S.shown) return;
  const s = S.byKey.get(S.shown);
  $("b-resume").textContent = t(s && S.open[s.id] ? "action.goTo" : "action.resume");
}

function fillCard(data) {
  const s = data.summary, d = data.details || {};
  const dl = $("card-list");
  dl.replaceChildren();
  const row = (label, value) => {
    if (value === null || value === undefined || value === "" || (Array.isArray(value) && !value.length)) return;
    dl.appendChild(el("dt", "", t(label)));
    const dd = el("dd");
    if (value instanceof Node) dd.appendChild(value); else dd.textContent = value;
    dl.appendChild(dd);
  };
  row("card.started", fmtDate(s.started));
  row("card.ended", fmtDate(s.ended));
  row("card.branch", s.branch);
  if (S.ov.multi_account) row("card.accounts", s.accounts.map(accountLabel).filter(Boolean).join(", "));
  row("card.models", (d.models || []).join(", "));
  row("card.versions", (d.versions || []).join(", "));
  if (typeof d.cost === "number") row("card.cost", d.cost.toLocaleString(LANG, { style: "currency", currency: "USD" }));
  if ((d.files || []).length) {
    const ul = el("ul", "files");
    for (const [path, n] of d.files) ul.appendChild(el("li", "", shortPath(path) + (n > 1 ? "  ×" + n : "")));
    row("card.files", ul);
  }
  if (s.prs.length) {
    const ul = el("ul");
    for (const pr of s.prs.filter((p) => SAFE_HREF.test(p.url))) { const li = el("li"); const a = el("a", "", pr.repository ? `${pr.repository} #${pr.number}` : pr.url); a.href = pr.url; li.appendChild(a); ul.appendChild(li); }
    row("card.prs", ul);
  }
  if (d.continued_in && S.byKey.has(d.continued_in)) {
    const b = el("button", "linkish", S.byKey.get(d.continued_in).title);
    b.type = "button";
    b.addEventListener("click", () => openKey(d.continued_in));
    row("card.next", b);
  }
  if (s.unreadable) row("card.unreadable", t("card.unreadable", { n: s.unreadable }));
  $("note").value = s.note || "";
}

function openKey(key) {
  $("q").value = "";
  S.query = "";
  S.results = null;
  const s = S.byKey.get(key);
  // open every folder on the way so the row is visible
  const walk = (folders) => folders.some((f) => (f.sessions.includes(key) || walk(f.children)) && (S.expanded.add(f.path), true));
  if (s) walk(S.ov.tree);
  renderList();
  const row = document.getElementById("row-" + key);
  if (row) setActive(row); else showSession(key);
}

// ---------- actions ----------

let toastTimer = null;
function toast(message, command) {
  const box = $("toast");
  box.replaceChildren(el("span", "", message));
  if (command) box.appendChild(el("code", "fallback-cmd", command));
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (box.hidden = true), command ? 12000 : 3500);
}

async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch (_) { /* file:// may refuse: fall back */ }
  const area = el("textarea");
  area.value = text;
  document.body.appendChild(area);
  area.select();
  const ok = document.execCommand("copy");
  area.remove();
  return ok;
}

async function resume(key) {
  const s = S.byKey.get(key);
  if (!s) return;
  const opts = await S.api.resume_options(key);
  if (!opts) return toast(t("reason.unknown"));
  const simple = S.open[s.id] || (opts.configs.length <= 1 && opts.terminals.length <= 1);
  if (simple) return finishResume(key, opts.config, opts.terminal);
  openResumeDialog(key, s, opts);
}

let resuming = false;
async function finishResume(key, config, terminal) {
  if (resuming) return;   // a held or repeated Enter asks once
  resuming = true;
  let r;
  try { r = await S.api.resume(key, config, terminal); } finally { resuming = false; }
  if (r.ok) {
    const term = (S.ov.terminals.find((x) => x.id === terminal) || {}).name || "";
    toast(r.action === "focused" ? t("resume.focused") : t("resume.launched", { terminal: term }));
    return;
  }
  const vars = { holder: r.holder || "?", cwd: shortPath(r.cwd) };
  toast(t("reason." + r.reason, vars), r.command);
}

let resumeFor = null;
function openResumeDialog(key, s, opts) {
  resumeFor = key;
  $("resume-title").textContent = t("resume.title", { title: s.title });
  const radios = (box, name, items, current, label) => {
    box.replaceChildren();
    for (const it of items) {
      const l = el("label");
      const input = el("input");
      input.type = "radio";
      input.name = name;
      input.value = it.id || it.path;
      input.checked = input.value === current;
      l.appendChild(input);
      l.appendChild(el("span", "", label(it)));
      box.appendChild(l);
    }
  };
  radios($("resume-account-list"), "config", opts.configs, opts.config, (c) => c.label);
  radios($("resume-terminal-list"), "terminal", opts.terminals, opts.terminal, (x) => x.name);
  $("resume-accounts").hidden = opts.configs.length <= 1;
  $("resume-terminals").hidden = opts.terminals.length <= 1;
  $("resume-command").textContent = opts.command || "";
  $("resume-dialog").showModal();
  const dialog = $("resume-dialog");
  const checked = dialog.querySelector("#resume-terminals:not([hidden]) input:checked") || dialog.querySelector("input:checked");
  if (checked) checked.focus();
}

$("resume-account-list").addEventListener("change", async (e) => {
  $("resume-command").textContent = (await S.api.copy_command(resumeFor, e.target.value)) || "";
});
$("resume-form").addEventListener("submit", () => {
  const f = new FormData($("resume-form"));
  finishResume(resumeFor, f.get("config"), f.get("terminal"));
});
$("resume-cancel").addEventListener("click", () => $("resume-dialog").close());

$("b-resume").addEventListener("click", () => S.shown && resume(S.shown));
$("b-copy").addEventListener("click", async () => {
  const opts = await S.api.resume_options(S.shown);
  if (opts && opts.command && await copyText(opts.command)) toast(t("action.copied"));
  else if (opts && opts.command) toast(t("action.copy"), opts.command);
});
$("b-folder").addEventListener("click", () => S.shown && S.api.open_folder(S.shown));
$("b-fav").addEventListener("click", async () => {
  const s = S.byKey.get(S.shown);
  if (!s || !(await S.api.set_favorite(S.shown, !s.favorite))) return;
  s.favorite = !s.favorite;
  $("b-fav").setAttribute("aria-pressed", String(s.favorite));
  $("b-fav").setAttribute("aria-label", t(s.favorite ? "action.unfavorite" : "action.favorite"));
  renderList();
});
$("b-card").addEventListener("click", () => {
  const card = $("card");
  card.hidden = !card.hidden;
  $("b-card").setAttribute("aria-expanded", String(!card.hidden));
});
let noteTimer = null;
$("note").addEventListener("input", () => {
  clearTimeout(noteTimer);
  const key = S.shown, text = $("note").value;
  noteTimer = setTimeout(async () => {
    if (await S.api.set_note(key, text)) {
      const s = S.byKey.get(key);
      if (s) s.note = text;
      toast(t("card.noteSaved"));
    }
  }, 700);
});

// export (A12)
const exportLabels = () => ({ user: t("role.user"), assistant: t("role.assistant"), meta: t("role.meta"),
  compaction: t("msg.compaction"), thinking: t("msg.thinking"), tool: t("export.tool"), abandoned: t("msg.abandoned"),
  agent: t("export.agent") });

// C10: the user sees what the file will contain before choosing where to save it.
async function updatePreview() {
  const p = await S.api.export_preview(S.shown, $("export-tech").checked, exportLabels());
  if (!p) return;
  const size = new Intl.NumberFormat(LANG, { style: "unit", unit: "kilobyte", maximumFractionDigits: 0 }).format(Math.max(1, p.size / 1024));
  $("export-size").textContent = t("export.preview", { size });
  $("export-preview").textContent = p.text + (p.truncated ? "\n…" : "");
  $("export-preview").scrollTop = 0;
}

$("b-export").addEventListener("click", () => {
  $("export-tech").checked = false;
  $("export-warning").hidden = true;
  $("export-preview").textContent = "";
  $("export-dialog").showModal();
  updatePreview();
});
$("export-tech").addEventListener("change", () => { $("export-warning").hidden = !$("export-tech").checked; updatePreview(); });
$("export-cancel").addEventListener("click", () => $("export-dialog").close());
$("export-copy").addEventListener("click", async () => {   // C10: the same Markdown as the file
  const text = await S.api.export_markdown(S.shown, $("export-tech").checked, exportLabels());
  if (text === null) return;
  const ok = await copyText(text);
  $("export-dialog").close();
  toast(t(ok ? "export.copied" : "export.copy_failed"));
});
$("export-form").addEventListener("submit", async () => {
  const fmt = new FormData($("export-form")).get("fmt");
  const r = await S.api.export(S.shown, fmt, $("export-tech").checked, exportLabels(), LANG);
  if (r.ok) toast(t("export.done", { path: shortPath(r.path) }));
  else if (r.reason === "inside_config") toast(t("export.inside_config"));
});

// settings
$("settings-btn").addEventListener("click", () => {
  $("s-lang").value = S.settings.lang || "";
  $("s-theme").value = S.settings.theme;
  $("s-notify").checked = S.settings.notifications;
  $("s-tools").checked = S.settings.show_tools;
  $("s-thinking").checked = S.settings.show_thinking;
  $("s-configs").value = (S.settings.extra_configs || []).join("\n");
  $("settings-dialog").showModal();
});
$("settings-cancel").addEventListener("click", () => $("settings-dialog").close());
$("settings-form").addEventListener("submit", async () => {
  const configs = $("s-configs").value.split("\n").map((x) => x.trim()).filter(Boolean);
  await S.api.set_setting("lang", $("s-lang").value || null);
  await S.api.set_setting("theme", $("s-theme").value);
  await S.api.set_setting("notifications", $("s-notify").checked);
  await S.api.set_setting("extra_configs", configs);
  await S.api.set_setting("show_tools", $("s-tools").checked);
  await S.api.set_setting("show_thinking", $("s-thinking").checked);
  toast(t("settings.saved"));
  await loadOverview();
  if (S.shown) showSession(S.shown);
});

// ---------- find in the session (CSS highlights: the DOM is never rewritten) ----------

let findRanges = [], findIndex = 0;
function runFind() {
  const q = $("find").value.trim().toLocaleLowerCase();
  findRanges = [];
  findIndex = 0;
  if (q) {
    const walker = document.createTreeWalker($("conversation"), NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (n.parentElement.closest("details:not([open]) > :not(summary)")) continue;
      const text = n.data.toLocaleLowerCase();
      for (let i = text.indexOf(q); i >= 0; i = text.indexOf(q, i + q.length)) {
        const r = new Range();
        r.setStart(n, i);
        r.setEnd(n, i + q.length);
        findRanges.push(r);
      }
    }
  }
  showFind();
}

function showFind() {
  if (!window.CSS || !CSS.highlights) return;
  CSS.highlights.set("find", new Highlight(...findRanges));
  const current = findRanges[findIndex];
  CSS.highlights.set("find-current", current ? new Highlight(current) : new Highlight());
  $("find-count").textContent = findRanges.length ? t("find.count", { i: findIndex + 1, n: findRanges.length }) : ($("find").value ? t("find.none") : "");
  if (current) current.startContainer.parentElement.scrollIntoView({ block: "center" });
}

function stepFind(d) {
  if (!findRanges.length) return;
  findIndex = (findIndex + d + findRanges.length) % findRanges.length;
  showFind();
}

function openFind() {
  if (!S.shown) return;
  $("conversation")._renderAll();   // find covers the whole session, not only the pages shown so far
  $("findbar").hidden = false;
  $("find").focus();
  $("find").select();
}

function closeFind() {
  $("findbar").hidden = true;
  findRanges = [];
  if (window.CSS && CSS.highlights) CSS.highlights.clear();
}

let findTimer = null;
$("find").addEventListener("input", () => { clearTimeout(findTimer); findTimer = setTimeout(runFind, 150); });
$("find").addEventListener("keydown", (e) => {
  if (e.key === "Enter") { stepFind(e.shiftKey ? -1 : 1); e.preventDefault(); }
  if (e.key === "Escape") { closeFind(); $("q").focus(); e.preventDefault(); }
});
$("find-next").addEventListener("click", () => stepFind(1));
$("find-prev").addEventListener("click", () => stepFind(-1));
$("find-close").addEventListener("click", closeFind);

// ---------- minimap and jumps: the whole session on one strip, the user's own messages one click away ----------

const MM = { items: [], prompts: [], byUuid: new Map(), cur: -1 };

// Claude Code writes some notices as user messages, wrapped in a tag (<task-notification>, <command-name>…).
const INJECTED = /^<[a-z][a-z-]*>/;

function promptText(item) {
  const b = item.blocks.find((x) => x.type === "text");
  return b ? b.nodes.map(textOf).join(" ").replace(/\s+/g, " ").trim() : "";
}

function buildMinimap(items) {
  const map = $("minimap");
  map.querySelectorAll(".mm-mark").forEach((m) => m.remove());
  MM.items = items;
  MM.prompts = [];
  MM.byUuid = new Map();
  MM.cur = -1;
  const top = (i) => `calc(12px + ${(i / Math.max(items.length - 1, 1)).toFixed(4)} * (100% - 24px))`;
  const mark = (cls, i) => { const m = el(cls === "mm-prompt" ? "button" : "span", "mm-mark " + cls); m.style.top = top(i); map.appendChild(m); return m; };
  items.forEach((it, i) => {
    if (it.type === "compaction") tipOn(mark("mm-compact", i), fmtDate(it.time), t("msg.compaction"));
    if (it.type !== "message") return;
    for (const b of it.blocks) if (b.type === "tool" && b.agent) tipOn(mark("mm-agent " + laneOf(b.agent), i), t("jump.agent") + (it.time ? " · " + fmtDate(it.time) : ""), b.summary || b.name);
    const text = it.role === "user" && !it.aside && promptText(it);
    if (!text || INJECTED.test(text)) return;
    const k = MM.prompts.length, m = mark("mm-prompt", i);
    m.type = "button";
    m.tabIndex = -1;   // keyboard users have Alt+arrows; hundreds of tab stops would trap them
    m.setAttribute("aria-label", t("jump.message", { n: k + 1 }) + " — " + text.slice(0, 80));
    m.addEventListener("click", () => jumpTo(k));
    tipOn(m, t("jump.message", { n: k + 1 }) + (it.time ? " · " + fmtDate(it.time) : ""), text);
    MM.prompts.push({ i, uuid: it.uuid, text, time: it.time, el: m });
    MM.byUuid.set(it.uuid, k);
  });
  const some = MM.prompts.length > 0;
  map.hidden = !some;
  $("jumps").hidden = !some;
  updateCurrent();
}

// One quick tip for every mark: what it is, when, and how it starts.
function tipOn(mark, head, text) {
  mark.addEventListener("pointerenter", () => {
    const tip = $("mm-tip");
    tip.replaceChildren(el("div", "mm-tip-when", head), el("div", "", (text || "").slice(0, 140)));
    tip.style.top = mark.style.top;
    tip.hidden = false;
  });
}
$("minimap").addEventListener("pointerleave", () => { $("mm-tip").hidden = true; });

// Current prompt: the last of the user's messages starting above the reading line, a third down the visible area.
function updateCurrent() {
  const r = $("reader"), head = $("reader-head").offsetHeight;
  const line = r.getBoundingClientRect().top + head + (r.clientHeight - head) / 3;
  let cur = -1;
  for (const m of $("conversation").querySelectorAll(":scope > .msg.user")) {
    const k = MM.byUuid.get(m.dataset.uuid);
    if (k === undefined) continue;
    if (m.getBoundingClientRect().top > line) break;
    cur = k;
  }
  if (MM.prompts.length && cur === -1 && $("conversation").querySelector(".earlier")) {
    const first = $("conversation").querySelector(":scope > .msg.user");   // pages before the shown ones are not in the DOM
    const k = first ? MM.byUuid.get(first.dataset.uuid) : undefined;
    if (k) cur = k - 1;
  }
  if (MM.prompts[MM.cur]) MM.prompts[MM.cur].el.classList.remove("cur");
  MM.cur = cur;
  const n = MM.prompts.length, p = MM.prompts[cur];
  if (p) p.el.classList.add("cur");
  $("mm-zone").hidden = !p;
  if (p) $("mm-zone").style.top = p.el.style.top;
  $("j-count").textContent = t("jump.count", { i: Math.max(cur + 1, 0), n });
  $("j-start").disabled = $("reader").scrollTop < 8 && !$("conversation").querySelector(".earlier");
  $("j-prev").disabled = cur <= 0;
  $("j-next").disabled = cur >= n - 1;
}
let currentFrame = 0;
$("reader").addEventListener("scroll", () => { cancelAnimationFrame(currentFrame); currentFrame = requestAnimationFrame(updateCurrent); });

function jumpTo(k) {
  const p = MM.prompts[k];
  if (!p) return;
  const conv = $("conversation");
  conv._reveal(p.i);
  const m = conv.querySelector(`[data-uuid="${CSS.escape(p.uuid)}"]`);
  if (!m) return;
  conv.querySelectorAll(".msg.target").forEach((x) => x.classList.remove("target"));
  m.classList.add("target");
  $("reader").style.scrollPaddingTop = $("reader-head").offsetHeight + "px";   // land below the sticky header
  m.scrollIntoView({ block: "start" });
  updateCurrent();
}

function jumpEdge(end) {
  const conv = $("conversation"), reader = $("reader");
  if (!S.shown) return;
  conv._reveal(end ? MM.items.length - 1 : 0);
  reader.scrollTop = end ? reader.scrollHeight : 0;
}

$("j-start").addEventListener("click", () => jumpEdge(false));
$("j-end").addEventListener("click", () => jumpEdge(true));
$("j-prev").addEventListener("click", () => jumpTo(Math.max(MM.cur - 1, 0)));
$("j-next").addEventListener("click", () => jumpTo(MM.cur + 1));

// ---------- global keys, links, live state ----------

document.addEventListener("keydown", (e) => {
  if (e.ctrlKey && e.key.toLowerCase() === "k") { $("q").focus(); $("q").select(); e.preventDefault(); }
  else if (e.ctrlKey && e.key.toLowerCase() === "f") { openFind(); e.preventDefault(); }
  else if (!S.shown || e.target.closest("input, textarea, select")) return;
  else if (e.ctrlKey && (e.key === "Home" || e.key === "End")) { jumpEdge(e.key === "End"); e.preventDefault(); }
  else if (e.altKey && e.key === "ArrowUp") { jumpTo(Math.max(MM.cur - 1, 0)); e.preventDefault(); }
  else if (e.altKey && e.key === "ArrowDown") { jumpTo(MM.cur + 1); e.preventDefault(); }
});

// R3: the window never navigates; web links open in the system browser through the bridge.
function interceptLink(e) {
  const a = e.target.closest && e.target.closest("a[href]");
  if (!a) return;
  e.preventDefault();
  S.api.open_url(a.getAttribute("href"));
}
document.addEventListener("click", interceptLink, true);
document.addEventListener("auxclick", interceptLink, true);
document.addEventListener("dragover", (e) => e.preventDefault());
document.addEventListener("drop", (e) => e.preventDefault());

async function poll() {
  let r;
  try { r = await S.api.poll(); } catch (_) { return; }
  const changed = JSON.stringify(r.open) !== JSON.stringify(S.open);
  S.open = r.open;
  if (r.generation !== S.generation) { await loadOverview(); return; }
  if (changed) {
    renderList();
    if (S.shown && S.byKey.has(S.shown)) { fillMeta(S.byKey.get(S.shown)); updateResumeLabel(); }
  }
}

window.addEventListener("focus", () => S.api && S.api.refresh().then((r) => r.changed && loadOverview()));
