// Blurs what identifies a person, in the browser, while the flow records. It is off by default: since
// 4 December 2026 every name and number on camera is invented, so nothing is blurred. EZ_BLUR=1 turns
// it on, only to re-record a documentation video that YouTube removed and kept removed after an appeal.
//
// What is blurred:
//   - patient names: the cast's names, from EZ_BLUR_NAMES (comma-separated) or cast.txt beside the
//     specs (one name per line), plus any value next to a "Full name" or "Patient name" label
//   - contact details: phone numbers, e-mail addresses, and values next to an address, PIN code,
//     phone or e-mail label
//   - IDs and birth dates: numbers of 10 or more digits (ABHA, Aadhaar, phone), record UUIDs,
//     tokens and keys, and values next to a date of birth, ID, MRN, ABHA, Aadhaar, passport,
//     password or OTP label, or under such a table heading
//   - photos and clinical images: photos (not icons, logos or small images), camera views, canvases,
//     frames that preview documents, and QR codes
//
// How it survives UI changes: nothing here names a Care component. An init script watches the page
// with a MutationObserver and judges every text node, field and image as it appears, before the
// browser paints it. Text is blurred through the CSS Custom Highlight API, which paints over ranges
// without touching the DOM that React owns; fields and images get a CSS filter. Neither moves the
// layout. Labels are read in English; pass other words in `labels` for another language.
import fs from "node:fs";
import path from "node:path";

import type { Page } from "@playwright/test";

export type BlurOptions = {
  /** More names to blur, such as a patient the spec creates off camera. */
  names?: string[];
  /** More label words whose values are blurred, such as an identifier your facility shows. */
  labels?: string[];
};

/** The cast's names: EZ_BLUR_NAMES (comma-separated), else cast.txt beside the specs. */
export function castNames(): string[] {
  const fromEnv = process.env.EZ_BLUR_NAMES;
  if (fromEnv) return fromEnv.split(",").map((n) => n.trim()).filter(Boolean);
  const file = path.resolve("cast.txt");
  if (!fs.existsSync(file)) return [];
  return fs
    .readFileSync(file, "utf8")
    .split("\n")
    .map((line) => line.replace(/#.*/, "").trim())
    .filter(Boolean);
}

let warned = false;

/** Installs the blur for every page and frame of this page's context. Call before the first navigation. */
export async function installBlur(page: Page, options: BlurOptions = {}): Promise<void> {
  const names = [...castNames(), ...(options.names ?? [])];
  if (!names.length && !warned) {
    warned = true;
    console.warn("blur: no names (EZ_BLUR_NAMES or cast.txt), so patient names are blurred only next to a name label.");
  }
  await page.context().addInitScript(blurInPage, { names, labels: options.labels ?? [] });
}

// Runs inside the page, so it must not use anything from outside this function.
function blurInPage(config: { names: string[]; labels: string[] }): void {
  const w = window as unknown as Record<string, unknown>;
  if (w.__ezBlur) return;
  w.__ezBlur = true;

  // Strong enough that a name in a heading is not readable either: the shadow scales with the font.
  const SHADOW = "0 0 0.8em rgb(40, 40, 40)";
  const FIELD_PX = 7;
  const MEDIA_PX = 18;
  const STYLE_ID = "__ez_blur_style__";
  const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  // ------------------------------------------------------------ what counts
  const LABEL = new RegExp(
    `\\b(?:${[
      "address", "pin ?code", "postal code", "zip ?code",
      "phone", "mobile", "whatsapp", "telephone", "emergency contact", "contact number", "e-?mail",
      "birth", "birth ?date", "dob", "born",
      "abha", "aadhaa?r", "mrn", "uhid", "id", "identifiers?", "passport",
      "password", "api key", "secret", "otp",
      "full name", "patient name",
      ...config.labels.map(esc),
    ].join("|")})\\b`,
    "i",
  );
  const tokens = new Set<string>();
  for (const raw of config.names) {
    const name = raw.trim().replace(/\s+/g, " ");
    if (!name) continue;
    tokens.add(name);
    for (const part of name.split(/[\s,.]+/)) if (part.length >= 3) tokens.add(part);
  }
  const sorted = [...tokens].sort((a, b) => b.length - a.length);
  const NAME = sorted.length ? new RegExp(`(?<![\\p{L}\\p{N}])(?:${sorted.map(esc).join("|")})(?![\\p{L}\\p{N}])`, "giu") : null;
  const PARTS = new Set(sorted.filter((t) => !t.includes(" ")).map((t) => t.toLowerCase()));
  const PATTERNS = [
    /[\w.%+-]+@[\w-]+(?:\.[\w-]+)*/g, // e-mail, ABHA address
    /\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, // record ids
    /\beyJ[\w-]+\.[\w-]+\.[\w-]+/g, // signed tokens
    /(?<![\w-])(?=[\w-]*\d)(?=[\w-]*[A-Za-z])[\w-]{32,}(?![\w-])/g, // keys
  ];
  // Phone numbers and long ID numbers: digit groups, kept only with 10 or more digits.
  const NUMBER = /(?<![\w+])(?:\+\d{1,3}[ -]?)?(?:\(\d{1,5}\)[ -]?)?\d{2,}(?:[ -]\d{2,})*(?!\w)/g;
  const DATE_START = /^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}/;
  const SAME_NODE_LABEL = /^\W*([^:\n]{1,40}?)\s*:\s*(\S[\s\S]*)$/;
  const SKIP = /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TITLE|TEXTAREA)$/;
  const FIELDS = "input, textarea, select";
  const MEDIA = "img, video, canvas, iframe, embed, object, svg";

  // A label is short, names a sensitive field, and carries no value of its own ("MRN: 1042" is a value).
  const isLabelText = (raw: string) => {
    const s = raw.replace(/\s+/g, " ").replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
    return s.length > 0 && s.length <= 48 && !/:\s*\S/.test(s) && (s.match(/\d/g) ?? []).length < 3 && LABEL.test(s);
  };

  // A value shown next to a label: the label is a small previous sibling of the value or of one of
  // its first few ancestors, and that ancestor is small and holds no other form field. Links,
  // buttons, tabs, menus and headings are never values here, so a tab named "Identifiers" does not
  // blur the tab after it; the patterns and names above still apply to them.
  const NOT_VALUES = "a, button, [role=tab], [role=menuitem], nav, th, label, legend, h1, h2, h3, h4, h5, h6";
  const nearLabel = (start: Element) => {
    if (!start.matches(FIELDS) && start.closest(NOT_VALUES)) return false;
    let el: Element | null = start;
    for (let depth = 0; el && depth < 4 && el !== document.body && el !== document.documentElement; depth += 1, el = el.parentElement) {
      if (el.childElementCount > 12) return false;
      let prev = el.previousSibling;
      while (prev && prev.nodeType === 3 && !(prev as Text).data.trim()) prev = prev.previousSibling;
      const small = prev && (prev.nodeType === 3 || (prev.nodeType === 1 && (prev as Element).querySelectorAll("*").length <= 3));
      if (prev && small && isLabelText(prev.textContent || "")) {
        if ((el.textContent || "").length > 300) return false;
        for (const field of el.querySelectorAll(FIELDS)) if (field !== start) return false;
        return true;
      }
    }
    return false;
  };

  const underHeading = (start: Element) => {
    const cell = start.closest("td, [role=cell], [role=gridcell]");
    if (!cell || !cell.parentElement) return false;
    const index = [...cell.parentElement.children].indexOf(cell);
    const table = cell.closest("table, [role=table], [role=grid]");
    const head = table?.querySelector("thead tr, [role=row]:has([role=columnheader])");
    const heading = head?.children[index];
    return !!heading && isLabelText(heading.textContent || "");
  };

  const patternSpans = (text: string) => {
    const out: [number, number][] = [];
    for (const re of PATTERNS) for (const m of text.matchAll(re)) out.push([m.index ?? 0, (m.index ?? 0) + m[0].length]);
    for (const m of text.matchAll(NUMBER)) {
      const at = m.index ?? 0;
      const end = at + m[0].length;
      if (m[0].replace(/\D/g, "").length < 10 || DATE_START.test(m[0]) || text[end] === ":") continue;
      out.push([at, end]);
    }
    if (NAME) for (const m of text.matchAll(NAME)) out.push([m.index ?? 0, (m.index ?? 0) + m[0].length]);
    return out;
  };

  const textSpans = (node: Text, parent: Element) => {
    const text = node.data;
    if (!text.trim()) return [];
    const out = patternSpans(text);
    if (isLabelText(text)) return out; // a label stays readable
    if (nearLabel(parent) || underHeading(parent)) {
      const lead = text.length - text.trimStart().length;
      return [[lead, text.trimEnd().length] as [number, number]];
    }
    const same = SAME_NODE_LABEL.exec(text);
    if (same && isLabelText(same[1])) out.push([text.length - same[2].length, text.length]);
    return out;
  };

  // A field holds a name when one of its words is a whole part of a cast name, anywhere in it. While
  // a name is being typed, the start of a part counts too, but only in a short value with no markup:
  // in a text area of HTML, "<div" is not the start of "Divya" (report templates, 30 November 2026).
  const namePrefix = (value: string) => {
    const words = value.split(/[^\p{L}]+/u).filter(Boolean).map((w) => w.toLowerCase());
    if (words.some((w) => PARTS.has(w))) return true;
    if (words.length > 4 || /[<>{}=;"]/.test(value)) return false;
    return words.some((w) => w.length >= 3 && [...PARTS].some((t) => t.startsWith(w)));
  };

  // ------------------------------------------------------------ painting
  const ensureStyle = () => {
    if (!document.documentElement || document.getElementById(STYLE_ID)) return;
    const style = document.createElement("style");
    style.id = STYLE_ID;
    style.textContent = [
      `::highlight(ez-blur) { color: transparent; text-shadow: ${SHADOW}, ${SHADOW}; }`,
      `[data-ez-blur-text], [data-ez-blur-field] { filter: blur(${FIELD_PX}px) !important; }`,
      `[data-ez-blur-media] { filter: blur(${MEDIA_PX}px) !important; clip-path: inset(0); }`,
    ].join("\n");
    document.documentElement.appendChild(style);
  };

  const HighlightClass = (window as unknown as { Highlight?: new () => Set<Range> }).Highlight;
  const registry = (CSS as unknown as { highlights?: Map<string, Set<Range>> }).highlights;
  const highlight = HighlightClass && registry ? new HighlightClass() : null;
  if (highlight && registry) registry.set("ez-blur", highlight);
  const tracked = new Map<Text, Range[]>();

  const toggle = (el: Element, attr: string, on: boolean) => {
    if (on && !el.hasAttribute(attr)) el.setAttribute(attr, "");
    else if (!on && el.hasAttribute(attr)) el.removeAttribute(attr);
  };

  const applyText = (node: Text) => {
    const old = tracked.get(node);
    if (old && highlight) for (const r of old) highlight.delete(r);
    tracked.delete(node);
    const parent = node.parentElement;
    if (!parent || SKIP.test(parent.tagName) || parent.closest("#__demo_cursor__")) return;
    const spans = textSpans(node, parent);
    if (!spans.length) return;
    // Without the Highlight API (old browsers), blur the whole element instead.
    if (!highlight) return toggle(parent, "data-ez-blur-text", true);
    const ranges = spans.map(([from, to]) => {
      const r = new Range();
      r.setStart(node, from);
      r.setEnd(node, to);
      highlight.add(r);
      return r;
    });
    tracked.set(node, ranges);
  };

  const applyField = (el: Element) => {
    const field = el as HTMLInputElement;
    const type = (el.getAttribute("type") || "").toLowerCase();
    if (/^(password|hidden|checkbox|radio|button|submit|reset|file|range|color|image)$/.test(type)) return;
    const value = el instanceof HTMLSelectElement ? el.selectedOptions[0]?.text || "" : field.value || "";
    let on = false;
    if (value.trim()) {
      const hint = [
        el.getAttribute("aria-label"), el.getAttribute("placeholder"), el.getAttribute("name"), el.id,
        el.getAttribute("autocomplete"), ...[...(field.labels || [])].map((l) => l.textContent),
      ].join(" ");
      on = type === "tel" || type === "email" || LABEL.test(hint) || nearLabel(el) || patternSpans(value).length > 0 || namePrefix(value);
    }
    toggle(el, "data-ez-blur-field", on);
  };

  const photoLike = (img: HTMLImageElement) => {
    const src = img.currentSrc || img.getAttribute("src") || "";
    if (/^data:image\/svg|\.svg(?:[?#]|$)/i.test(src)) return false;
    if (/logo|icon|emoji|flag|sprite/i.test(`${src} ${img.alt} ${img.getAttribute("class") || ""}`)) return false;
    if (img.complete && img.naturalWidth > 0 && (img.naturalWidth < 40 || img.naturalHeight < 40)) return false;
    const box = img.getBoundingClientRect();
    return !(img.complete && box.width > 0 && box.width < 28 && box.height < 28);
  };

  const applyMedia = (el: Element) => {
    const tag = el.localName;
    const hint = `${el.getAttribute("class") || ""} ${el.getAttribute("alt") || ""} ${el.getAttribute("aria-label") || ""} ${el.id}`;
    let on: boolean;
    if (/\bqr|qr[-_ ]?code/i.test(hint)) on = true;
    else if (tag === "video" || tag === "iframe" || tag === "embed" || tag === "object") on = true;
    else if (tag === "canvas") on = (el as HTMLCanvasElement).width >= 48 && (el as HTMLCanvasElement).height >= 48;
    else if (tag === "img") on = photoLike(el as HTMLImageElement);
    // qrcode.react draws its squares with crisp edges; icons do not.
    else on = el.getAttribute("shape-rendering") === "crispEdges" || !!el.querySelector('[shape-rendering="crispEdges"]');
    toggle(el, "data-ez-blur-media", on);
  };

  const scan = (root: Node) => {
    if (root.nodeType === 3) return applyText(root as Text);
    if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;
    const el = root as Element;
    if (root.nodeType === 1) {
      if (el.id === STYLE_ID || el.id === "__demo_cursor__") return;
      if (el.matches(MEDIA)) applyMedia(el);
      if (el.matches(FIELDS)) applyField(el);
    }
    for (const m of el.querySelectorAll(MEDIA)) applyMedia(m);
    for (const f of el.querySelectorAll(FIELDS)) applyField(f);
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) applyText(n as Text);
  };

  // ------------------------------------------------------------ watching
  // Mutation callbacks run before the next paint, so new content is blurred in its first frame.
  new MutationObserver((records) => {
    ensureStyle();
    for (const r of records) {
      if (r.type === "childList") r.addedNodes.forEach(scan);
      else if (r.type === "characterData") {
        if (r.target.nodeType === 3) applyText(r.target as Text);
      } else if (r.target.nodeType === 1) {
        const el = r.target as Element;
        if (el.matches(MEDIA)) applyMedia(el);
        if (el.matches(FIELDS)) applyField(el);
      }
    }
  }).observe(document, {
    childList: true,
    subtree: true,
    characterData: true,
    attributes: true,
    attributeFilter: ["src", "srcset", "value", "type", "width", "height"],
  });

  // Typing, and values the app sets from code (React sets .value without an event).
  const onField = (e: Event) => {
    if (e.target instanceof Element && e.target.matches(FIELDS)) applyField(e.target);
  };
  addEventListener("input", onField, true);
  addEventListener("change", onField, true);
  const queued = new Set<Element>();
  for (const proto of [HTMLInputElement.prototype, HTMLTextAreaElement.prototype]) {
    const d = Object.getOwnPropertyDescriptor(proto, "value");
    if (!d || !d.set) continue;
    const set = d.set;
    Object.defineProperty(proto, "value", {
      ...d,
      set(this: Element, v: string) {
        set.call(this, v);
        if (!queued.size) queueMicrotask(() => { for (const el of queued) applyField(el); queued.clear(); });
        queued.add(this);
      },
    });
  }
  // An image's real size is known only once it loads: small ones are icons after all.
  addEventListener("load", (e) => { if (e.target instanceof HTMLImageElement) applyMedia(e.target); }, true);

  setInterval(() => {
    for (const [node, ranges] of tracked) {
      if (node.isConnected) continue;
      if (highlight) for (const r of ranges) highlight.delete(r);
      tracked.delete(node);
    }
  }, 3000);

  if (document.documentElement) {
    ensureStyle();
    scan(document.documentElement);
  }
}
