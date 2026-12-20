// GINO Helper: a chat with fixed questions and answers. No free text, no AI, nothing is sent anywhere.
import { keepAwake } from "./camera.js";
import { STRINGS } from "./strings.js";
import {
  $, button, classify, dangerFirst, dangerSigns, getLang, icon, kindOf, link, resultCard, resultKeys, t,
} from "./ui.js";

const COUNT_MS = 60000;
const PLAUSIBLE = [15, 120]; // breaths a minute; anything else is a counting mistake, not a result
const YOUNG_INFANT_MONTHS = 2;

// ---------- Voice ----------
const speech = window.speechSynthesis;
let voiceOn = false;

/** The voice for the chosen language; null when this phone has none. Hindi leads when both are shown. */
function speakerFor(lang) {
  const voices = speech.getVoices();
  return voices.find((voice) => voice.lang.toLowerCase().startsWith(lang)) ?? (voices.length ? null : undefined);
}

function speak(lines) {
  speech?.cancel();
  if (!voiceOn) return;
  const english = getLang() === "en";
  const voice = speakerFor(english ? "en" : "hi");
  if (voice === null) return; // a wrong voice would read Hindi as nonsense
  for (const [key, vars = {}] of lines) {
    const text = STRINGS[key][english ? 1 : 0].replace(/\{(\w+)\}/g, (_, name) => vars[name] ?? "");
    const words = new SpeechSynthesisUtterance(text);
    words.lang = english ? "en-IN" : "hi-IN";
    if (voice) words.voice = voice;
    speech.speak(words);
  }
}

// ---------- Chat ----------
/** Draw the helper for one check into slot. Returns a clean-up function. */
export function mountHelper(slot, check, level = "h2") {
  slot.innerHTML = `<section class="card helper" aria-labelledby="helper-title">
    <div class="helper-head"><${level} id="helper-title" tabindex="-1">${t("helper_title")}</${level}>
      ${speech ? '<button type="button" class="voice" id="voice"></button>' : ""}</div>
    <p class="hint" id="voice-note" role="status"></p>
    <div class="helper-log" role="log"></div><div class="actions helper-choices"></div>
    <p class="hint helper-footer">${t("helper_footer")}</p></section>`;
  const log = $(".helper-log", slot);
  const choices = $(".helper-choices", slot);
  let spoken = []; // the newest messages, for "Read aloud"
  let stopCounting = null;
  let opened = false; // the first message must not take the focus from the result

  /** One turn: what the helper says, then the answers: [kind, icon, text, link or function]. */
  function ask(lines, options, card = "", cardText = []) {
    const said = lines.map((line) => [line].flat());
    const turn = Object.assign(document.createElement("div"), { className: "helper-turn", tabIndex: -1 });
    turn.innerHTML = card + said.map(([key, vars]) => `<p class="bubble">${t(key, vars)}</p>`).join("");
    log.append(turn);
    choices.innerHTML = options.map(([kind, name, key, action], i) => (typeof action === "string"
      ? link(kind, name, key, action) : button(kind, name, key, `data-choice="${i}"`))).join("");
    choices.querySelectorAll("[data-choice]").forEach((choice) => {
      const [, , key, action] = options[choice.dataset.choice];
      choice.onclick = () => {
        log.insertAdjacentHTML("beforeend", `<p class="bubble bubble-you">${t(key)}</p>`);
        action();
      };
    });
    if (opened) {
      turn.focus({ preventScroll: true });
      turn.scrollIntoView({ block: "start" });
    }
    opened = true;
    spoken = [...cardText, ...said];
    speak(spoken);
  }

  const retake = ["primary", "camera", "retake", `#/record?mode=${check.mode}&again=${check.checkId}`];
  const toDanger = ["secondary", "alert", "h_opt_danger", () => danger()];
  const toCrying = ["secondary", "chest", "h_opt_crying", () => crying()];
  const toTips = ["secondary", "light", "h_opt_tips", () => tips()];
  const toCount = ["secondary", "wave", "h_opt_count", () => countTogether()];
  const toOther = ["secondary", "question", "h_opt_other", () => other()];
  const toMenu = ["secondary", "back", "h_opt_menu", () => menu()];
  const toHelp = ["secondary", "pin", "get_help", `#/get-help?id=${check.checkId}`];
  const call = ["danger", "phone", "call_108", "tel:108"];

  const tipKey = `h_tip_${check.reason_code}` in STRINGS ? `h_tip_${check.reason_code}` : "h_tip_general";

  function menu() { ask(["h_hello"], [toDanger, toCrying, toTips, toCount, toHelp, toOther]); }
  function tips() { ask([tipKey], [retake, toCrying, toMenu]); }
  function other() { ask(["h_other"], [toHelp, toDanger, toMenu]); }

  function crying() {
    const calm = ["primary", "check", "h_calm_yes", () => ask(["h_ready", "h_tip_general"], [retake, toCount, toMenu])];
    ask(["h_calm", "h_calm_ask"], [calm,
      ["secondary", "redo", "h_calm_no", () => ask(["h_calm_wait", "h_calm_ask"], [calm, toDanger, toMenu])]]);
  }

  function danger(number = 0, unsure = false) {
    const signs = ["drink", "sleepy", "fits", "chest", ...(check.age_months < YOUNG_INFANT_MONTHS ? ["temperature"] : [])];
    if (number === signs.length) return ask([unsure ? "h_other" : "h_none"], unsure ? [call, toHelp, toMenu] : [toHelp, toCount, toMenu]);
    return ask(["h_sign_ask", `danger_${signs[number]}`], [
      ["secondary", "alert", "yes", goNow], ["secondary", "next", "no", () => danger(number + 1, unsure)],
      ["secondary", "question", "not_sure", () => danger(number + 1, true)]]);
  }
  function goNow() {
    ask([], [call, toHelp, toMenu], `<section class="result result-fast"><h3 class="result-title">${icon("alert")}${t("h_go_title")}</h3>
      <div class="result-body"><p class="advice">${t("h_go")}</p></div></section>`, [["h_go_title"], ["h_go"]]);
  }

  // ---------- Count together ----------
  function countTogether() { ask(["h_count_how"], [["primary", "wave", "h_count_start", startCount], toMenu]); }

  function startCount() {
    speech?.cancel();
    const release = keepAwake();
    const end = Date.now() + COUNT_MS;
    let breaths = 0;
    const box = document.createElement("div"); // takes the place of the answers until the minute is over
    box.className = "tapper";
    box.innerHTML = `<p class="tap-left"><strong>60</strong> ${t("seconds")}</p>
      <button type="button" class="tap"><strong>0</strong>${t("h_tap")}</button>${button("secondary", "stop", "h_count_stop")}`;
    choices.replaceChildren(box);
    const finish = (whole) => {
      stopCounting();
      if (whole) counted(breaths); else ask(["h_count_broken"], [["primary", "redo", "h_count_again", startCount], toMenu]);
    };
    const timer = setInterval(() => {
      const left = end - Date.now();
      $(".tap-left strong", box).textContent = Math.max(0, Math.ceil(left / 1000));
      if (left <= 0) finish(true);
    }, 100);
    // Breaths are missed while the page is hidden, and a count that is too low is dangerous.
    const hidden = () => document.hidden && finish(false);
    document.addEventListener("visibilitychange", hidden);
    stopCounting = () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", hidden);
      release();
      stopCounting = null;
    };
    $(".tap", box).onclick = () => {
      if (Date.now() < end) $(".tap strong", box).textContent = breaths += 1;
    };
    $(".button", box).onclick = () => finish(false);
    $(".tap", box).focus({ preventScroll: true });
    box.scrollIntoView({ block: "center" });
  }

  function counted(bpm) {
    const again = ["secondary", "redo", "h_count_again", startCount];
    if (bpm < PLAUSIBLE[0] || bpm > PLAUSIBLE[1]) return ask([["h_count_odd", { n: bpm }]], [again, call, toMenu]);
    const own = { bpm, age_months: check.age_months, mode: check.mode, classification: classify(bpm, check.age_months) };
    const kind = kindOf(own);
    const card = `<div class="counted"><p class="label">${t("counted_by_you")}</p>${resultCard(own, "h3")}</div>`;
    const notes = [...(kindOf(check) === "FAST" && kind !== "FAST" ? ["h_count_conflict"] : []), "h_count_unsaved"];
    const urgent = kind === "FAST" || kindOf(check) === "FAST";
    return ask(notes, [...(urgent && check.mode !== "asha" ? [call] : []), toHelp, toDanger, again, toMenu],
      dangerFirst(own) ? dangerSigns("h3") + card : card, [["counted_by_you"], ...resultKeys(own).map((key) => [key])]);
  }

  // ---------- Start ----------
  if (speech) {
    const draw = () => {
      $("#voice", slot).innerHTML = icon(voiceOn ? "mute" : "voice") + t(voiceOn ? "voice_off" : "voice_on");
      const missing = voiceOn && speakerFor(getLang() === "en" ? "en" : "hi") === null;
      $("#voice-note", slot).innerHTML = missing ? t("voice_missing") : "";
    };
    speech.getVoices(); // some browsers load the list only when asked
    draw();
    $("#voice", slot).onclick = () => { voiceOn = !voiceOn; draw(); speak(spoken); };
  }
  if (kindOf(check) === "INCONCLUSIVE") ask(["h_hello_unclear", tipKey, "h_hello"], [toDanger, toCrying, toCount, toHelp, toOther]);
  else menu();
  return () => { stopCounting?.(); speech?.cancel(); };
}
