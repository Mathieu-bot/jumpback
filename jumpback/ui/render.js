"use strict";
// Builds the conversation DOM from data. Never parses HTML (spec R3): createElement and text only.

const SAFE_TAGS = {
  p: [], h1: [], h2: [], h3: [], h4: [], h5: [], h6: [], ul: [], li: [], blockquote: [], code: [], em: [],
  strong: [], del: [], hr: [], br: [], table: [], thead: [], tbody: [], tr: [],
  ol: ["start"], th: ["align"], td: ["align"], pre: ["data-lang"], a: ["href"], span: ["class"],
};
const SAFE_HREF = /^(https?:\/\/|mailto:)/i;
const SAFE_CLASS = /^tok-[a-z]$/;
const SAFE_IMAGE = /^data:image\/(png|jpeg|gif|webp);base64,[A-Za-z0-9+/=]+$/;

function el(tag, className, text) {
  const e = document.createElement(tag);
  if (className) e.className = className;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}

function textOf(node) {
  return typeof node === "string" ? node : (node[2] || []).map(textOf).join("");
}

// Second line of defence: the core already whitelists, the UI checks again.
function buildNode(node) {
  if (typeof node === "string") return document.createTextNode(node);
  if (!Array.isArray(node) || !SAFE_TAGS.hasOwnProperty(node[0])) return document.createTextNode(textOf(node));
  const [tag, attrs, children] = node;
  const e = document.createElement(tag);
  for (const name of SAFE_TAGS[tag]) {
    const value = attrs && attrs[name];
    if (typeof value !== "string") continue;
    if (name === "href" && !SAFE_HREF.test(value)) continue;
    if (name === "class" && !SAFE_CLASS.test(value)) continue;
    e.setAttribute(name, value);
  }
  for (const c of children || []) e.appendChild(buildNode(c));
  return e;
}

function buildNodes(list) {
  const f = document.createDocumentFragment();
  for (const n of list || []) f.appendChild(buildNode(n));
  return f;
}

function setImage(slot, url) {
  if (typeof url !== "string" || !SAFE_IMAGE.test(url)) return;
  const img = document.createElement("img");
  img.alt = "";
  img.src = url;
  slot.replaceChildren(img);
}

// ---------- time ----------

function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return isNaN(d) ? "" : d.toLocaleString(LANG, { dateStyle: "medium", timeStyle: "short" });
}

function relTime(iso) {
  if (!iso) return "";
  const d = new Date(iso), s = (Date.now() - d) / 1000;
  if (isNaN(d)) return "";
  if (s < 60) return t("time.justNow");
  const rtf = new Intl.RelativeTimeFormat(LANG, { numeric: "auto" });
  for (const [unit, sec] of [["minute", 60], ["hour", 3600], ["day", 86400], ["week", 604800]]) {
    const next = { minute: 3600, hour: 86400, day: 604800, week: 2629800 }[unit];
    if (s < next) return rtf.format(-Math.floor(s / sec), unit);
  }
  return d.toLocaleDateString(LANG, { day: "numeric", month: "short", year: "numeric" });
}

// ---------- conversation ----------

const IMAGE_OBSERVER = new IntersectionObserver((entries) => {
  for (const e of entries) {
    if (!e.isIntersecting) continue;
    IMAGE_OBSERVER.unobserve(e.target);
    e.target._load();
  }
}, { root: document.getElementById("reader"), rootMargin: "400px" });

function imageSlot(ctx, ref, auto) {
  const slot = el("div", "image-slot");
  const button = el("button", "linkish", t("image.show"));
  button.type = "button";
  slot._load = async () => setImage(slot, await ctx.api.image(ctx.key, ctx.agent, ref));
  button.addEventListener("click", () => slot._load());
  slot.appendChild(button);
  if (auto) IMAGE_OBSERVER.observe(slot);
  return slot;
}

async function toolBody(block, ctx, ref) {
  const body = el("div", "tool-body");
  const detail = await ctx.api.tool(ctx.key, ctx.agent, ref);
  if (!detail) return body;
  body.appendChild(el("h4", "", t("tool.input")));
  const input = el("pre");
  input.appendChild(buildNodes(detail.input));
  body.appendChild(input);
  if (!block.has_result) {
    body.appendChild(el("h4", "", t("tool.noResult")));
    return body;
  }
  body.appendChild(el("h4", "", block.error ? t("tool.error") : t("tool.result")));
  const out = el("pre", typeof detail.result === "string" ? "result-text" : "");
  if (typeof detail.result === "string") out.textContent = detail.result; else out.appendChild(buildNodes(detail.result));
  body.appendChild(out);
  if (detail.truncated) {
    const more = el("button", "linkish", t("tool.more"));
    more.type = "button";
    more.addEventListener("click", async () => {
      const full = await ctx.api.full_result(ctx.key, ctx.agent, ref);
      if (typeof full === "string") { out.className = "result-text"; out.textContent = full; more.remove(); }
    });
    body.appendChild(more);
  }
  block.images.forEach((imgRef) => body.appendChild(imageSlot(ctx, imgRef, false)));
  return body;
}

function renderTool(block, ctx, ref) {
  const wrap = document.createDocumentFragment();
  const d = el("details", "tool");
  if (block.error) d.classList.add("error");
  if (block.agent) d.classList.add("agent");
  if (block.name === "SendMessage") d.classList.add("message");
  const s = el("summary");
  s.appendChild(el("span", "name", block.name || "?"));
  s.appendChild(el("span", "sum", block.summary));
  d.appendChild(s);
  d.addEventListener("toggle", async () => { if (d.open && !d._filled) { d._filled = true; d.appendChild(await toolBody(block, ctx, ref)); } });
  wrap.appendChild(d);
  if (block.agent) wrap.appendChild(agentToggle(block.agent, ctx));
  return wrap;
}

// Each subagent gets one of four lane colours, stable for its id.
function laneOf(agentId) {
  let h = 0;
  for (const ch of String(agentId)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return "lane" + (h % 4);
}

function agentToggle(agentId, ctx) {
  const box = el("div", "agent-box " + laneOf(agentId));
  const button = el("button", "linkish", t("agent.open"));
  button.type = "button";
  button.setAttribute("aria-expanded", "false");
  let thread = null;
  button.addEventListener("click", async () => {
    if (thread) {
      const open = thread.hidden;
      thread.hidden = !open;
      button.textContent = t(open ? "agent.hide" : "agent.open");
      button.setAttribute("aria-expanded", String(open));
      return;
    }
    const data = await ctx.api.session(ctx.key, agentId);
    if (!data) return;
    thread = el("div", "agent-thread");
    const inner = el("div", "conversation-inner");
    thread.appendChild(inner);
    box.appendChild(thread);
    renderItems(inner, data.items, { ...ctx, agent: agentId });
    button.textContent = t("agent.hide");
    button.setAttribute("aria-expanded", "true");
  });
  box.appendChild(button);
  return box;
}

// What the reading settings leave out. Subagents and messages between agents always stay: they carry the graph.
function isShown(block, item, ctx) {
  if (ctx.target && item.uuid === ctx.target) return true;
  if (item.aside && !ctx.tools) return false;   // slash commands, their output, injected messages
  if (block.type === "thinking") return ctx.thinking;
  if (block.type === "tool") return ctx.tools || !!block.agent || block.name === "SendMessage";
  return true;
}

// A message with nothing left to show is not drawn, and does not break a speaker's run.
function isDrawn(item, ctx) {
  if (item.type === "notice") return ctx.tools;
  return item.type !== "message" || item.blocks.some((b) => isShown(b, item, ctx));
}

function shownBefore(items, i, from, ctx) {
  for (let j = i - 1; j >= from; j--) if (isDrawn(items[j], ctx)) return items[j];
  return null;
}

// Who is speaking, drawn as well as written: a person for the user, a spark for Claude.
const WHO_ICONS = {
  user: "M8 8.2a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-5.5 6c.4-2.9 2.6-4.4 5.5-4.4s5.1 1.5 5.5 4.4Z",
  assistant: "M8 1.5c.6 3.8 2.7 5.9 6.5 6.5-3.8.6-5.9 2.7-6.5 6.5-.6-3.8-2.7-5.9-6.5-6.5C5.3 7.4 7.4 5.3 8 1.5Z",
};

function whoIcon(role) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("class", "who-icon");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", WHO_ICONS[role]);
  path.setAttribute("fill", "currentColor");
  svg.appendChild(path);
  return svg;
}

function renderMessage(item, ctx, index, prev) {
  const m = el("article", "msg " + item.role);
  m.dataset.uuid = item.uuid;
  if (item.abandoned) { m.classList.add("abandoned"); }
  // Same speaker as just before: one header for the run, the time stays on hover.
  const cont = prev && prev.type === "message" && prev.role === item.role && prev.abandoned === item.abandoned;
  if (cont) m.classList.add("cont");
  if (cont && item.time) m.title = fmtDate(item.time);
  const who = el("div", "who");
  const name = el("span", "name", t("role." + item.role));
  if (WHO_ICONS[item.role]) name.prepend(whoIcon(item.role));
  who.appendChild(name);
  if (item.time) {
    const time = el("time", "", fmtDate(item.time));
    time.dateTime = item.time;
    who.appendChild(time);
  }
  if (item.abandoned) who.appendChild(el("span", "flag", t("msg.abandoned")));
  if (!cont) m.appendChild(who);
  const body = el("div", "body");
  item.blocks.forEach((b, i) => {
    const ref = index + "." + i;
    if (!isShown(b, item, ctx)) return;
    if (b.type === "text") {
      body.appendChild(buildNodes(b.nodes));
    } else if (b.type === "image") {
      body.appendChild(imageSlot(ctx, ref, true));
    } else if (b.type === "thinking") {
      const d = el("details", "thinking");
      d.appendChild(el("summary", "", t("msg.thinking")));
      d.addEventListener("toggle", () => { if (d.open && !d._filled) { d._filled = true; d.appendChild(el("div", "body", b.text)); } });
      body.appendChild(d);
    } else if (b.type === "tool") {
      body.appendChild(renderTool(b, ctx, ref));
    }
  });
  m.appendChild(body);
  return m;
}

function renderItem(item, ctx, index, prev) {
  if (!isDrawn(item, ctx)) return document.createComment("");
  if (item.type === "message") return renderMessage(item, ctx, index, prev);
  if (item.type === "compaction") return el("p", "sep", "— " + t("msg.compaction") + " —");
  if (item.type === "notice") return el("pre", "notice", item.text);
  return document.createComment("");
}

// Renders in pages, the next one when the reader scrolls near the end: a long session stays light (spec 8).
const PAGE = 150;
const MORE = new IntersectionObserver((entries) => {
  for (const e of entries) if (e.isIntersecting) e.target._more();
}, { root: document.getElementById("reader"), rootMargin: "1500px" });

// at: index to show first (a search hit); the session then starts a little before it.
function renderItems(container, items, ctx, at = -1) {
  if (container._sentinel) MORE.unobserve(container._sentinel);
  container.replaceChildren();
  let start = at > PAGE ? at - 30 : 0, i = start;
  const sentinel = (container._sentinel = el("div"));
  const earlier = el("button", "linkish earlier", t("msg.earlier"));
  earlier.type = "button";
  const add = (end) => {
    const f = document.createDocumentFragment();
    for (; i < Math.min(items.length, end); i++) f.appendChild(renderItem(items[i], ctx, i, shownBefore(items, i, start, ctx)));
    sentinel.before(f);
    if (i >= items.length) { MORE.unobserve(sentinel); sentinel.remove(); }
  };
  const addEarlier = (from) => {
    const f = document.createDocumentFragment();
    for (let j = from; j < start; j++) f.appendChild(renderItem(items[j], ctx, j, shownBefore(items, j, from, ctx)));
    const reader = document.getElementById("reader"), height = reader.scrollHeight;
    earlier.after(f);
    reader.scrollTop += reader.scrollHeight - height;   // keep what the user was reading in place
    start = from;
    if (!start) earlier.remove();
  };
  earlier.addEventListener("click", () => addEarlier(Math.max(0, start - PAGE)));
  if (start) container.appendChild(earlier);
  container.appendChild(sentinel);
  sentinel._more = () => {
    add(i + PAGE);
    // A page of hidden items leaves the sentinel in view, and the observer only reports changes: ask again.
    if (i < items.length) { MORE.unobserve(sentinel); MORE.observe(sentinel); }
  };
  container._renderAll = () => { if (start) addEarlier(0); add(items.length); };
  // reveal(j): make item j present in the DOM (the minimap and jump keys go anywhere in one step).
  container._reveal = (j) => { if (j < start) addEarlier(Math.max(0, j - 30)); if (j >= i) add(j + 20); };
  add(Math.max(start + PAGE, at + 20));
  if (i < items.length) MORE.observe(sentinel);
}
