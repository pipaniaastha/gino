// Small shared helpers: text, icons, storage and repeated components.
import { STRINGS } from "./strings.js";

export const $ = (selector, root = document) => root.querySelector(selector);
export const esc = (value) => String(value).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

// localStorage can be missing or blocked (private tabs); fall back to memory.
const memory = {};
export const store = {
  get(key, fallback) {
    try {
      const raw = localStorage.getItem(`gino.${key}`);
      if (raw !== null) return JSON.parse(raw);
    } catch { /* use memory */ }
    return key in memory ? memory[key] : fallback;
  },
  set(key, value) {
    memory[key] = value;
    try {
      localStorage.setItem(`gino.${key}`, JSON.stringify(value));
      return true;
    } catch {
      return false;
    }
  },
};

export const getLang = () => document.documentElement.dataset.lang || "both";

const fill = (text, vars) => text.replace(/\{(\w+)\}/g, (_, name) => vars[name] ?? "");

/** Both languages as markup; CSS shows the chosen one(s). pair is a key or [hi, en]. */
export function t(pair, vars = {}) {
  const [hi, en] = Array.isArray(pair) ? pair : STRINGS[pair];
  return `<span class="t"><span class="hi" lang="hi">${esc(fill(hi, vars))}</span>` +
    `<span class="en" lang="en">${esc(fill(en, vars))}</span></span>`;
}

/** Plain text in the chosen language(s), for attributes and the page title. */
export function plain(key, vars = {}) {
  const [hi, en] = STRINGS[key].map((text) => fill(text, vars));
  return { hi, en, both: `${hi} / ${en}` }[getLang()];
}

const ICONS = {
  back: '<path d="M15 5l-7 7 7 7"/>',
  next: '<path d="M9 5l7 7-7 7"/>',
  settings: '<path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="3"/><circle cx="8" cy="17" r="3"/>',
  home: '<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>',
  worker: '<circle cx="9" cy="7" r="4"/><path d="M2 21v-1a7 7 0 0 1 12-5M18 14v7M14.5 17.5h7"/>',
  family: '<rect x="3" y="4" width="11" height="17" rx="2"/><path d="M7 17.5h3M17.5 8a6 6 0 0 1 0 9M20 5.5a10 10 0 0 1 0 14"/>',
  stand: '<rect x="7" y="2" width="10" height="15" rx="2"/><path d="M12 17v4M6 21h12"/>',
  chest: '<circle cx="12" cy="5" r="3"/><path d="M5 21v-6a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v6M8 16.5h2l1.5-2.5 1.5 4 1-1.5h2"/>',
  light: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M5 19l1.4-1.4M17.6 6.4L19 5"/>',
  camera: '<rect x="2" y="6" width="13" height="12" rx="2"/><path d="M15 11l7-4v10l-7-4z"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4"/>',
  wave: '<path d="M2 12h3l2.5-6 4 13 3.500-10 2 3h5"/>',
  phone: '<path d="M5 3h4l2 5-2.500 1.500a12 12 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/>',
  alert: '<path d="M12 3L2 20h20zM12 10v4M12 17v.1"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.1"/>',
  question: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.300c-.7.3-1 .8-1 1.700M12 16.500v.1"/>',
  bell: '<path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4"/>',
  share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.700 10.700l6.600-4.200M8.700 13.300l6.600 4.200"/>',
  check: '<path d="M4 12l5 5L20 6"/>',
  pin: '<path d="M12 21c5-6 7-9 7-12a7 7 0 0 0-14 0c0 3 2 6 7 12z"/><circle cx="12" cy="9" r="2.500"/>',
  chat: '<path d="M4 5h16v11H11l-5 4v-4H4zM8 10.5h.1M12 10.5h.1M16 10.5h.1"/>',
  voice: '<path d="M4 9v6h4l5 4V5L8 9zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11"/>',
  mute: '<path d="M4 9v6h4l5 4V5L8 9zM17 9.5l5 5M22 9.5l-5 5"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  list: '<path d="M9 6h11M9 12h11M9 18h11M4 6h.1M4 12h.1M4 18h.1"/>',
  print: '<path d="M7 9V4h10v5M7 17H4V9h16v8h-3M7 14h10v6H7z"/>',
  download: '<path d="M12 4v12M7 11l5 5 5-5M4 16v4h16v-4"/>',
  redo: '<path d="M20 11a8 8 0 1 0-2 6M20 4v7h-7"/>',
  undo: '<path d="M4 11a8 8 0 1 1 2 6M4 4v7h7"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="1"/>',
};
export const icon = (name) =>
  `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;

export const notice = (kind, body) =>
  `<div class="notice notice-${kind}">${icon({ ok: "check", info: "info", warn: "alert" }[kind])}<div>${body}</div></div>`;

export const button = (kind, name, key, attributes = "") =>
  `<button type="button" class="button button-${kind}" ${attributes}>${icon(name)}${t(key)}</button>`;
export const link = (kind, name, key, href) =>
  `<a class="button button-${kind}" href="${esc(href)}">${icon(name)}${t(key)}</a>`;
export const callButton = () => link("danger", "phone", "call_108", "tel:108");

/** Error summary, shown at the top and focused, as GOV.UK and the NHS do. */
export function showProblem(slot, body) {
  slot.innerHTML = `<div class="problem" role="alert" tabindex="-1">${icon("alert")}` +
    `<div><h2>${t("problem")}</h2><div>${body}</div></div></div>`;
  slot.firstElementChild.focus();
}

export function steps(current) {
  const names = ["step_record", "step_count", "step_result"];
  return `<ol class="steps" aria-label="${esc(plain("step_status", { n: current }))}">` + names.map((name, i) => {
    const state = i + 1 < current ? "done" : i + 1 === current ? "now" : "todo";
    return `<li class="${state}"${state === "now" ? ' aria-current="step"' : ""}>` +
      `<span class="dot">${state === "done" ? icon("check") : i + 1}</span>${t(name)}</li>`;
  }).join("") + "</ol>";
}

// Same cut-offs as core/analyze.py (WHO / SAANS).
export const cutoffFor = (age) => (age < 2 ? 60 : age < 12 ? 50 : 40);
const BORDERLINE_BPM = 2;

export function classify(bpm, age) {
  const over = bpm - cutoffFor(age);
  return Math.abs(over) <= BORDERLINE_BPM ? "BORDERLINE" : over > 0 ? "FAST" : "NOT_FAST";
}

export const STATUS = {
  FAST: { tone: "fast", icon: "alert" },
  NOT_FAST: { tone: "notfast", icon: "info" },
  BORDERLINE: { tone: "borderline", icon: "redo" },
  INCONCLUSIVE: { tone: "unclear", icon: "question" },
};

/** The result to show. Anything this app does not know is treated as no result, never as good news. */
export const kindOf = (check) => (check.classification in STATUS ? check.classification : "INCONCLUSIVE");

/** Scale from 0 to 100 breaths/min with the age cut-off drawn as a line. */
export function rateScale(bpm, cutoff) {
  const marker = bpm === null ? "" :
    `<span class="scale-marker" style="left:${Math.min(100, Math.max(0, bpm))}%"></span>`;
  return `<div class="scale" aria-hidden="true"><div class="scale-bar">` +
    `<span class="scale-fast" style="left:${cutoff}%"></span>` +
    `<span class="scale-cutoff" style="left:${cutoff}%"></span>${marker}</div>` +
    `<div class="scale-labels"><span>0</span><b style="left:${cutoff}%">${cutoff}</b><span>100</span></div></div>`;
}

export function measurement(bpm, age) {
  const cutoff = cutoffFor(age);
  return `<div class="measure"><div class="measure-main"><span class="number">${bpm ?? "–"}</span>` +
    `<span class="unit">${t("bpm")}</span></div>` +
    `<p class="age-limit">${t(`age_limit_${age < 2 ? 0 : age < 12 ? 2 : 12}`, { n: cutoff })}</p></div>${rateScale(bpm, cutoff)}`;
}

/** The count on a chart of age against breaths per minute, with the WHO cut-offs. Nothing is drawn without a count. */
export function ageChart(check) {
  const kind = kindOf(check);
  const { bpm, age_months: age } = check;
  if (kind === "INCONCLUSIVE" || typeof bpm !== "number") return "";
  const zone = kind.toLowerCase();
  const [left, right, top, bottom, low, high] = [30, 314, 8, 208, 10, 90];
  const x = (months) => left + (months / 60) * (right - left);
  const y = (rate) => bottom - ((Math.min(high, Math.max(low, rate)) - low) / (high - low)) * (bottom - top);
  const steps = [[0, 2], [2, 12], [12, 60]];
  const box = (look, from, to, above, below) =>
    `<rect class="zone-${look}" x="${x(from)}" y="${above}" width="${x(to) - x(from)}" height="${below - above}"/>`;
  const zones = steps.map(([from, to]) => {
    const cutoff = cutoffFor(from);
    const [over, under] = [y(cutoff + BORDERLINE_BPM), y(cutoff - BORDERLINE_BPM)];
    return box("fast", from, to, top, over) + box("borderline", from, to, over, under) + box("not_fast", from, to, under, bottom);
  }).join("");
  const limit = `M${steps.map(([from, to]) => `${x(from)} ${y(cutoffFor(from))}H${x(to)}`).join("L")}`;
  const dot = [x(age + 0.5), y(bpm)]; // age is in completed months: the middle of that month
  const before = age > 45; // the number goes left of the dot near the right edge
  // On the page rather than in an attribute, so that it follows the language buttons.
  const label = STRINGS.age_chart_label.map((text, lang) =>
    fill(text, { age, n: bpm, zone: STRINGS[`zone_${zone}`][lang], cutoff: cutoffFor(age) }));
  return `<figure class="card age-chart"><h2>${t("age_chart")}</h2>
    <p class="caption">${t(kind === "FAST" && check.mode === "asha" ? "caption_fast_asha" : `caption_${zone}`)}</p>
    <div><p class="unseen" id="age-chart-label">${t(label)}</p><p class="hint">${t("bpm")}</p>
    <svg viewBox="0 0 320 230" role="img" aria-labelledby="age-chart-label">
      ${zones}<path class="limit" d="${limit}"/>
      ${[20, 40, 50, 60, 80].map((rate) => `<text x="${left - 6}" y="${y(rate) + 5}" text-anchor="end">${rate}</text>`).join("")}
      ${[0, 12, 24, 36, 48, 59].map((months) => `<text x="${x(months)}" y="${bottom + 18}" text-anchor="middle">${months}</text>`).join("")}
      <path class="lead-line" d="M${dot[0]} ${bottom}V${dot[1]}"/><circle cx="${dot[0]}" cy="${dot[1]}" r="8"/>
      <text class="dot-value" x="${dot[0] + (before ? -14 : 14)}" y="${dot[1] + (dot[1] < 20 ? 8 : 6)}" text-anchor="${before ? "end" : "start"}">${bpm}</text>
    </svg>
    <p class="hint center">${t("age_axis")}</p></div>
    <ul class="legend"><li><i class="key-child"></i>${t("zone_child")}</li>
      ${["fast", "borderline", "not_fast"].map((name) => `<li><i class="key-${name}"></i>${t(`zone_${name}`)}</li>`).join("")}</ul></figure>`;
}

/** The title and the advice for a result, as text keys. */
export function resultKeys(check) {
  const asha = check.mode === "asha";
  return {
    FAST: asha ? ["fast_asha", "do_fast_asha"] : ["fast_ghar", "do_fast_ghar"],
    NOT_FAST: ["not_fast", "do_not_fast"],
    BORDERLINE: ["borderline", asha ? "do_borderline_asha" : "do_borderline"],
    INCONCLUSIVE: ["inconclusive", "do_inconclusive"],
  }[kindOf(check)];
}

export function resultCard(check, level = "h1") {
  const kind = kindOf(check);
  const look = STATUS[kind];
  const [title, advice] = resultKeys(check);
  const unclear = kind === "INCONCLUSIVE";
  return `<section class="result result-${look.tone}">
    <${level} class="result-title" tabindex="-1">${icon(look.icon)}${t(title)}</${level}>
    <div class="result-body">${unclear ? "" : measurement(check.bpm, check.age_months)}
      <p class="advice">${t(advice)}</p>
      ${unclear ? `<p class="reason">${t([check.reason.hi, check.reason.en])}</p>` : ""}</div></section>`;
}

export const dangerSigns = (level = "h2") => `<section class="card danger"><${level}>${icon("alert")}${t("danger_title")}</${level}>
  <p>${t("danger_lead")}</p>
  <ul>${["drink", "sleepy", "fits", "chest"].map((sign) => `<li>${t(`danger_${sign}`)}</li>`).join("")}</ul></section>`;

// GINO misses some children who breathe fast, so families see the danger signs before "not detected".
export const dangerFirst = (check) => kindOf(check) === "NOT_FAST" && check.mode !== "asha";

export function formatTime(iso) {
  const locale = getLang() === "en" ? "en-IN" : "hi-IN";
  return new Date(iso).toLocaleString(locale,
    { day: "numeric", month: "long", hour: "numeric", minute: "2-digit", numberingSystem: "latn" });
}
