// Screens and navigation. Each screen draws itself into <main> and may return a clean-up function.
import * as api from "./api.js";
import { Alarm } from "./alarm.js";
import { CLIP_SECONDS, Camera, cameraAvailable, keepAwake } from "./camera.js";
import { BreathChart } from "./chart.js";
import { RESULT_TEXT, csvName, download, villageCsv } from "./csv.js";
import { mountHelper } from "./helper.js";
import * as push from "./push.js";
import {
  $, STATUS, button, callButton, classify, dangerFirst, dangerSigns, esc, formatTime, getLang, icon, kindOf, link,
  measurement, notice, plain, resultCard, showProblem, steps, store, t,
} from "./ui.js";

const MAX_BYTES = 100 * 1024 * 1024;
const POLL_MS = 2000;
const SLOW_AFTER_MS = 45000;
const RESULT_TIMEOUT_MS = 180000;
const FAMILY_POLL_MS = 5000;
const FAMILY_ALERT_MS = 24 * 3600 * 1000;
const VILLAGE_MAX = 100; // the server sends at most this many checks
const VILLAGE_LOOKUPS = 6; // at the same time
const MAX_NAMES = 2000;

const main = $("#main");
const state = { mode: "ghar", age: "", childName: "", clip: null, record: null };
const settings = () => ({ parentName: "", email: "", ashaName: "", village: "", ashaPhone: "", ...store.get("settings", {}) });
/** Names of children, written by an ASHA worker. They are kept on this phone and never sent. */
const childNames = {
  get(checkId) {
    const names = store.get("names", {});
    return Object.hasOwn(names, checkId) ? names[checkId] : "";
  },
  set(checkId, name) {
    if (!name) return;
    const names = Object.entries({ ...store.get("names", {}), [checkId]: name });
    store.set("names", Object.fromEntries(names.slice(-MAX_NAMES)));
  },
};
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const errorText = (error, fallback) => t(error?.text ?? fallback);

/** Private code for the checks made on this phone. Alerts and the family screen are tied to it. */
function householdCode() {
  let code = store.get("household", null);
  if (!code) {
    const letters = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    code = "Home-" + [...crypto.getRandomValues(new Uint8Array(10))].map((n) => letters[n % 32]).join("");
    store.set("household", code);
  }
  return code;
}

const backLink = (href, key = "back") => `<a class="back" href="${esc(href)}">${icon("back")}${t(key)}</a>`;
const rowLink = (name, title, sub, href) => `<a class="row-link" href="${href}">${icon(name)}<span>
  <strong>${t(title)}</strong><span class="sub">${t(sub)}</span></span>${icon("next")}</a>`;
/** The ways to more help, under every result. from: the screen to come back to, if not the result. */
function helpLinks(check, { from = "", helper = true } = {}) {
  const query = `?id=${check.checkId}${from && `&from=${from}`}`;
  return `<div class="stack">${helper ? rowLink("chat", "need_help", "need_help_sub", `#/helper${query}`) : ""}
    ${rowLink("pin", "get_help", "get_help_sub", `#/get-help${query}`)}</div>`;
}
/** The coloured band under the header: whose check this is. No band on screens that belong to neither. */
function showMode(mode) {
  const band = $("#mode-band");
  band.hidden = !mode;
  document.body.dataset.mode = mode ?? "";
  if (mode) band.innerHTML = `<span class="wrap">${icon(mode === "asha" ? "worker" : "home")}${t(`band_${mode}`)}</span>`;
}
/** Back from a help screen to where the user came from. */
const backToCheck = (params) => (params.get("from") === "family" ? backLink("#/family")
  : params.get("id") ? backLink(`#/result?id=${params.get("id")}`, "back_result") : backLink("#/", "go_home"));
const villageLink = () => rowLink("list", "village_title", "village_link_sub", "#/village");
const pill = (kind) => `<span class="pill pill-${STATUS[kind].tone}">${icon(STATUS[kind].icon)}${t(RESULT_TEXT[kind])}</span>`;
const heading = (key) => `<h1 tabindex="-1">${t(key)}</h1>`;

// ---------- Home ----------
function home() {
  const { parentName, ashaName, village } = settings();
  const choice = (mode, name, person) => `
    <a class="choice choice-${mode}" href="#/record?mode=${mode}"><span class="choice-icon">${icon(name)}</span>
      <span class="choice-text"><strong>${t(mode)}</strong>
      <span class="sub">${person ? t("hello", { name: person }) : t(`${mode}_sub`)}</span></span>${icon("next")}</a>`;
  main.innerHTML = `
    <div class="intro">${heading("home_title")}<p class="lead">${t("home_lead")}</p></div>
    <section class="stack" aria-labelledby="who"><h2 id="who">${t("who")}</h2>
      ${choice("ghar", "home", parentName)}${choice("asha", "worker", ashaName)}</section>
    <div class="stack">${village ? villageLink() : ""}
      ${rowLink("family", "family_link", "family_link_sub", "#/family")}</div>
    <p class="quiet">${icon("lock")}${t("privacy")}</p>`;
}

// ---------- Settings ----------
function settingsScreen() {
  const now = settings();
  const field = (id, key, hint, attributes = "") => `
    <div class="field"><label for="${id}">${t(key)}</label>
      ${hint ? `<p class="hint" id="${id}-hint">${t(hint)}</p>` : ""}<p class="error" id="${id}-error"></p>
      <input id="${id}" value="${esc(now[id])}" maxlength="100" ${attributes}
        aria-describedby="${hint ? `${id}-hint ` : ""}${id}-error"></div>`;
  main.innerHTML = `${backLink("#/")}${heading("settings")}<p class="lead">${t("settings_lead")}</p>
    <div id="message" aria-live="polite"></div>
    <form class="stack" novalidate>
      <fieldset class="card"><legend>${t("parent_group")}</legend>
        ${field("parentName", "name", "", 'autocomplete="name"')}
        ${field("email", "email", "email_hint", 'type="email" inputmode="email" autocomplete="email"')}
        ${field("ashaPhone", "ashaPhone", "ashaPhone_hint", 'type="tel" inputmode="tel" autocomplete="off"')}</fieldset>
      <fieldset class="card"><legend>${t("asha_group")}</legend>
        ${field("ashaName", "name", "", 'autocomplete="name"')}
        ${field("village", "village", "village_hint")}</fieldset>
      <button class="button button-primary">${icon("check")}${t("save")}</button>
    </form>`;
  const form = $("form", main);
  const message = $("#message");
  form.onsubmit = async (event) => {
    event.preventDefault();
    const next = {};
    for (const id of ["parentName", "email", "ashaName", "village", "ashaPhone"]) {
      next[id] = $(`#${id}`).value.trim().replace(/\s+/g, " ");
    }
    const digits = next.ashaPhone.replace(/\D/g, "").length;
    const problems = {
      email: next.email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(next.email) ? "bad_email" : "",
      ashaPhone: next.ashaPhone && !(/^\+?[\d\s()-]+$/.test(next.ashaPhone) && digits >= 7 && digits <= 15) ? "bad_phone" : "",
    };
    for (const [id, problem] of Object.entries(problems)) {
      $(`#${id}`).setAttribute("aria-invalid", String(Boolean(problem)));
      $(`#${id}-error`).innerHTML = problem ? t(problem) : "";
    }
    const wrong = Object.entries(problems).filter(([, problem]) => problem);
    if (wrong.length) return showProblem(message, wrong.map(([id, problem]) => `<a href="#${id}" data-focus="${id}">${t(problem)}</a>`).join(""));

    let text = store.set("settings", next) ? notice("ok", t("saved")) : notice("warn", t("saved_session"));
    const subscription = `${next.email} ${householdCode()}`;
    if (next.email && subscription !== store.get("subscribed", "")) {
      const save = $("button", form);
      save.disabled = true;
      try {
        const reply = await api.subscribe(next.email, householdCode());
        store.set("subscribed", subscription);
        text += notice("info", t([reply.message.hi, reply.message.en]));
      } catch (error) {
        text += notice("warn", t("subscribe_failed") + (error.text ? `<p>${t(error.text)}</p>` : ""));
      }
      save.disabled = false;
    }
    message.innerHTML = text;
    if (message.isConnected) window.scrollTo({ top: 0 });
  };
}

// ---------- Record: age, then camera ----------
function record(params) {
  if (params.get("mode")) { // a new visit, not the way back from the camera
    state.mode = params.get("mode") === "asha" ? "asha" : "ghar";
    // Only a retake keeps the name and age: the next child must not get them. A wrong age is a wrong limit.
    const again = params.get("again");
    state.childName = childNames.get(again);
    if (state.mode === "asha") state.age = again && state.record?.checkId === again ? state.record.age_months : "";
  }
  showMode(state.mode);
  const live = cameraAvailable();
  main.innerHTML = `${backLink("#/")}${steps(1)}${heading("age_title")}<div id="message"></div>
    <div class="card"><div><label for="age">${t("age_label")}</label>
      <p class="hint" id="age-hint">${t("age_hint")}</p><p class="error" id="age-error"></p></div>
      <div class="stepper"><button type="button" class="square" id="less" aria-label="${esc(plain("younger"))}">${icon("minus")}</button>
        <input id="age" inputmode="numeric" maxlength="2" autocomplete="off" value="${esc(state.age)}"
          aria-describedby="age-hint age-error">
        <button type="button" class="square" id="more" aria-label="${esc(plain("older"))}">${icon("plus")}</button>
        <span class="stepper-unit">${t("months")}</span></div></div>
    ${state.mode === "asha" ? `<div class="card"><div><label for="child-name">${t("child_name")}</label>
      <p class="hint" id="child-name-hint">${t("child_name_hint")}</p>
      <input id="child-name" maxlength="60" autocomplete="off" value="${esc(state.childName)}" aria-describedby="child-name-hint"></div></div>` : ""}
    <section class="card"><h2>${t("before")}</h2><ul class="tips">
      <li>${icon("stand")}${t("tip_stand")}</li><li>${icon("chest")}${t("tip_chest")}</li>
      <li>${icon("light")}${t("tip_light")}</li></ul></section>
    ${state.mode === "asha" && !settings().village ? notice("info", `<a href="#/settings">${t("no_village")}</a>`) : ""}
    ${live ? "" : notice("info", t("phone_camera_hint"))}
    <div class="actions">${button("primary", "camera", live ? "open_camera" : "phone_camera", 'id="open"')}
      ${button("secondary", "upload", "upload_file", 'id="upload"')}</div>
    ${state.mode === "asha" ? villageLink() : ""}
    <input type="file" id="file" accept="video/*" hidden>
    <input type="file" id="native" accept="video/*" capture="environment" hidden>`;

  const message = $("#message");
  const input = $("#age");
  const readAge = () => (/^\d{1,2}$/.test(input.value.trim()) && Number(input.value) < 60 ? Number(input.value) : null);
  const checkAge = () => {
    const age = readAge();
    input.setAttribute("aria-invalid", String(age === null));
    $("#age-error").innerHTML = age === null ? t("bad_age") : "";
    if (age === null) showProblem(message, `<a href="#age" data-focus="age">${t("bad_age")}</a>`);
    else { message.innerHTML = ""; state.age = age; }
    return age !== null;
  };
  const nudge = (by) => {
    const age = readAge();
    input.value = age === null ? (by > 0 ? 1 : 0) : Math.min(59, Math.max(0, age + by));
    state.age = input.value;
  };
  input.oninput = () => { state.age = input.value; };
  if ($("#child-name")) $("#child-name").oninput = (event) => { state.childName = event.target.value; };
  $("#less").onclick = () => nudge(-1);
  $("#more").onclick = () => nudge(1);
  $("#upload").onclick = () => checkAge() && $("#file").click();
  $("#open").onclick = () => { if (checkAge()) { if (live) go("#/camera"); else $("#native").click(); } };
  $("#file").onchange = $("#native").onchange = (event) => {
    const file = event.target.files[0];
    if (!file) return;
    // Some phones give no type, so only refuse a type that is clearly something else.
    if (file.type && !file.type.startsWith("video/")) showProblem(message, t("file_type"));
    else if (file.size > MAX_BYTES) showProblem(message, t("file_big"));
    else sendClip(file);
    event.target.value = "";
  };
}

function sendClip(blob) {
  state.clip = { blob, age: Number(state.age), mode: state.mode,
    childName: state.mode === "asha" ? state.childName.trim().replace(/\s+/g, " ") : "" };
  go("#/count");
}

function cameraScreen() {
  if (state.age === "" || !cameraAvailable()) return go("#/record", true);
  showMode(state.mode);
  main.innerHTML = `${backLink("#/record")}${steps(1)}${heading("camera_title")}<div id="message"></div>
    <div class="viewfinder" id="viewfinder"><video playsinline muted></video>
      <div class="guide"><span>${t("box")}</span></div>
      <div class="view-dark" role="status" id="dark"></div>
      <div class="view-count" id="count" hidden><strong></strong>${t("seconds")}</div></div>
    <p class="lead center" id="status" role="status">${t("camera_opening")}</p>
    <div class="progress" id="bar" hidden><span></span></div>
    <div class="actions">${button("primary", "camera", "start", 'id="start" disabled')}
      ${button("secondary", "stop", "stop", 'id="stop" hidden')}</div>`;
  const camera = new Camera($("video", main));
  const release = keepAwake();
  const [start, stop, status, count, bar, message] =
    ["#start", "#stop", "#status", "#count", "#bar", "#message"].map((id) => $(id));
  let run = 0; // increases with each attempt, so that an old one cannot continue
  let dark = false;

  const idle = () => {
    start.hidden = false;
    stop.hidden = count.hidden = bar.hidden = true;
    $("#viewfinder").classList.remove("recording");
    status.innerHTML = t("hold");
  };
  const showLeft = (left) => {
    $("strong", count).textContent = left;
    $("span", bar).style.width = `${((CLIP_SECONDS - left) / CLIP_SECONDS) * 100}%`;
  };

  camera.open().then(() => { start.disabled = false; idle(); }).catch((error) => {
    if (camera.closed) return;
    status.innerHTML = "";
    showProblem(message, t(error.name === "NotAllowedError" ? "camera_denied" : "camera_failed"));
  });
  const light = setInterval(() => {
    const now = camera.isDark();
    if (now !== dark) $("#dark").innerHTML = now ? icon("light") + t("dark") : "";
    dark = now;
  }, 500);

  start.onclick = async () => {
    const mine = ++run;
    message.innerHTML = "";
    start.hidden = true;
    stop.hidden = count.hidden = false;
    status.innerHTML = t("ready");
    for (let left = 3; left > 0; left--) { // lets the phone settle after the tap
      $("strong", count).textContent = left;
      await wait(1000);
      if (mine !== run) return;
    }
    $("#viewfinder").classList.add("recording");
    bar.hidden = false;
    status.innerHTML = t("recording");
    showLeft(CLIP_SECONDS);
    try {
      const clip = await camera.record(showLeft);
      if (mine === run) sendClip(clip);
    } catch {
      if (mine !== run) return;
      idle();
      showProblem(message, t("interrupted"));
    }
  };
  stop.onclick = () => { run++; camera.stopRecording(); idle(); start.focus(); };
  return () => { run++; clearInterval(light); camera.close(); release(); };
}

// ---------- Count ----------
function count(params) {
  let id = params.get("id");
  if (!id && !state.clip) return go("#/", true);
  const mode = state.clip?.mode ?? params.get("mode");
  if (mode === "asha" || mode === "ghar") showMode(mode);
  let alive = true;
  let upload = null;
  const release = keepAwake();

  /** share: 0-1, or null when the length of the wait is unknown. */
  const setShare = (share) => {
    const bar = $(".progress", main);
    bar.classList.toggle("unknown", share === null);
    if (share === null) return;
    const percent = Math.round(share * 100);
    bar.setAttribute("aria-valuenow", percent);
    $("span", bar).style.width = `${percent}%`;
    $(".percent", main).textContent = `${percent}%`;
  };
  const show = (key, sub, share) => {
    main.innerHTML = `${steps(2)}<div class="busy"><svg class="breath-wave" viewBox="0 0 240 64" aria-hidden="true">
        <path d="M0 32h30c10 0 12-24 24-24s14 48 28 48 14-48 28-48 14 48 28 48 14-48 28-48 14 24 24 24h50"/></svg>
      ${heading(key)}<div class="progress" role="progressbar" aria-label="${esc(plain(key))}"><span></span></div>
      <p class="percent" aria-hidden="true"></p><p class="lead" id="sub" role="status">${sub ? t(sub) : ""}</p></div>`;
    setShare(share);
    $("h1", main).focus();
  };
  const fail = (body, retry) => {
    main.innerHTML = `${steps(2)}<div id="message"></div><div class="actions">
      ${button("primary", "redo", "try_again", 'id="again"')}${link("secondary", "home", "go_home", "#/")}</div>`;
    $("#again").onclick = retry;
    showProblem($("#message"), body);
  };

  const send = async () => {
    const { blob, age } = state.clip;
    show("uploading", null, 0);
    try {
      const target = await api.createUpload(age, mode,
        mode === "asha" ? { village: settings().village } : { family: householdCode() });
      if (!alive) return;
      upload = api.putClip(target, blob, (share) => alive && setShare(share));
      await upload.done;
      if (!alive) return;
      id = target.checkId;
      childNames.set(id, state.clip.childName);
      state.clip = null;
      history.replaceState(null, "", `#/count?id=${id}&mode=${mode}`); // a reload now waits instead of sending again
      poll();
    } catch (error) {
      if (alive) fail(errorText(error, "upload_failed"), send);
    }
  };
  const poll = async () => {
    show("counting", "counting_sub", null);
    const started = Date.now();
    let connected = false;
    let slow = false;
    while (alive && Date.now() - started < RESULT_TIMEOUT_MS) {
      try {
        const reply = await api.getResult(id);
        connected = true;
        if (!alive) return;
        if (reply.status === "DONE") {
          state.record = reply;
          go(`#/result?id=${id}`, true);
          return;
        }
      } catch (error) {
        if (alive && error.status === 400) return void fail(errorText(error, "not_ready"), poll);
        connected = false; // a short network drop must not lose the result
      }
      if (alive && !slow && Date.now() - started > SLOW_AFTER_MS) {
        slow = true;
        $("#sub").innerHTML = t("counting_slow");
      }
      await wait(POLL_MS);
    }
    if (alive) fail(t(connected ? "result_timeout" : "load_failed"), poll);
  };
  if (id) poll(); else send();
  return () => { alive = false; upload?.abort(); release(); };
}

/** Get a finished check from memory or the server, then draw it. */
function withRecord(params, drawCheck) {
  const draw = (check) => { showMode(check.mode === "asha" ? "asha" : "ghar"); return drawCheck(check); };
  const id = params.get("id");
  if (!id) return go("#/", true);
  if (state.record?.checkId === id) return draw(state.record);
  let alive = true;
  let cleanup;
  const load = async () => {
    main.innerHTML = `<p class="lead center" role="status">${t("loading")}</p>`;
    let body;
    try {
      const reply = await api.getResult(id);
      if (!alive) return;
      if (reply.status === "DONE") {
        state.record = reply;
        cleanup = draw(reply);
        $("h1", main)?.focus({ preventScroll: true }); // the danger signs can be above the title
        return;
      }
      body = t("not_ready");
    } catch (error) {
      if (!alive) return;
      body = errorText(error, "load_failed");
    }
    main.innerHTML = `<div id="message"></div><div class="actions">
      ${button("primary", "redo", "try_again", 'id="again"')}${link("secondary", "home", "go_home", "#/")}</div>`;
    $("#again").onclick = load;
    showProblem($("#message"), body);
  };
  load();
  return () => { alive = false; cleanup?.(); };
}

// ---------- Result ----------
const hasWave = (check) => check.waveform?.values?.length > 0;

const result = (params) => withRecord(params, (check) => {
  const kind = kindOf(check);
  const again = `#/record?mode=${check.mode}&again=${check.checkId}`;
  const breathsLink = (look) =>
    (hasWave(check) ? link(look, "wave", "show_breaths", `#/breaths?id=${check.checkId}`) : "");
  const checkAgain = link("secondary", "redo", "check_again", again);
  let buttons = breathsLink("primary") + checkAgain;
  if (kind === "INCONCLUSIVE" || kind === "BORDERLINE") buttons = link("primary", "redo", "retake", again) + breathsLink("secondary");
  else if (kind === "FAST" && check.mode === "ghar") buttons = callButton() + breathsLink("secondary") + checkAgain;
  // After an unclear result the helper is already open; otherwise it is one tap away.
  const actions = `<div class="actions">${buttons}</div>${
    kind === "INCONCLUSIVE" ? `<div id="helper"></div>${helpLinks(check, { helper: false })}` : helpLinks(check)}`;
  const row = (key, value) => `<div><dt>${t(key)}</dt><dd>${value}</dd></div>`;
  const cards = dangerFirst(check) ? dangerSigns() + resultCard(check) + actions
    : kind === "NOT_FAST" ? resultCard(check) + dangerSigns() + actions
      : resultCard(check) + actions + dangerSigns();
  main.innerHTML = `${backLink("#/", "go_home")}${steps(3)}${cards}
    <section class="card"><h2>${t("details")}</h2><dl>
      ${row("d_age", t("d_age_value", { n: check.age_months }))}
      ${check.clean_seconds ? row("d_clean", t("d_clean_value", { n: Math.round(check.clean_seconds) })) : ""}
      ${kind === "INCONCLUSIVE" ? "" : row("d_counted", check.corrected ? t("d_manual", { n: check.auto_bpm }) : t("d_auto"))}
      ${row("d_time", esc(formatTime(check.createdAt)))}</dl></section>`;
  return kind === "INCONCLUSIVE" ? mountHelper($("#helper"), check) : undefined;
});

// ---------- Helper ----------
const helper = (params) => withRecord(params, (check) => {
  main.innerHTML = `${backToCheck(params)}<div id="helper"></div>`;
  return mountHelper($("#helper"), check, "h1");
});

// ---------- Get help ----------
/** A Google Maps search. The words are fixed: no location, age or result is in the address. */
const mapLink = (key, words) => `<a class="button button-secondary" target="_blank" rel="noopener noreferrer"
  href="https://www.google.com/maps/search/?api=1&amp;query=${encodeURIComponent(words)}">${icon("pin")}${t(key)}</a>`;

function getHelp(params) {
  if (state.record && state.record.checkId === params.get("id")) showMode(state.record.mode === "asha" ? "asha" : "ghar");
  const { ashaPhone } = settings();
  main.innerHTML = `${backToCheck(params)}${heading("get_help")}<p class="lead">${t("get_help_lead")}</p>
    <div class="actions">${callButton()}
      ${ashaPhone ? link("secondary", "phone", "call_asha", `tel:${ashaPhone.replace(/[^\d+]/g, "")}`) : ""}
      ${mapLink("find_centre", "primary health centre near me")}${mapLink("find_doctor", "paediatrician near me")}</div>
    <p class="quiet">${icon("lock")}${t("maps_note")}</p>
    ${ashaPhone ? "" : notice("info", `<a href="#/settings">${t("add_asha_phone")}</a>`)}`;
}

// ---------- Every breath ----------
const breaths = (params) => withRecord(params, (check) => {
  const backTo = `#/result?id=${check.checkId}`;
  if (!hasWave(check)) {
    main.innerHTML = `${backLink(backTo, "back_result")}${heading("breaths_title")}${notice("info", t("no_wave"))}`;
    return undefined;
  }
  const editable = check.mode === "asha";
  const unclear = kindOf(check) === "INCONCLUSIVE";
  const saved = [...check.breath_times];
  let marks = [...saved];
  const past = [];
  const changed = () => marks.length !== saved.length || marks.some((mark, i) => mark !== saved[i]);

  main.innerHTML = `${backLink(backTo, "back_result")}${heading("breaths_title")}
    <div class="card" id="summary" aria-live="polite"></div>
    ${editable && unclear ? notice("info", t("still_inconclusive")) : ""}
    <p class="lead">${t(editable ? "edit_lead" : "breaths_lead")}</p>
    <canvas class="chart" ${editable ? 'tabindex="0" role="application"' : 'role="img"'}></canvas>
    <ul class="legend"><li><i class="key-breath"></i>${t("legend_breath")}</li>
      ${editable ? `<li><i class="key-added"></i>${t("legend_added")}</li>` : ""}
      <li><i class="key-flagged"></i>${t("legend_flagged")}</li></ul>
    <div id="message" aria-live="polite"></div>
    ${editable ? `<div class="actions">${button("primary", "check", "save_count", 'id="save" disabled')}
      ${button("secondary", "undo", "undo", 'id="undo" disabled')}</div>` : ""}`;

  const canvas = $("canvas", main);
  const message = $("#message");
  const draw = () => {
    // Same formula as core: breaths in the clean part, per clean minute.
    const rate = (marks.length / check.clean_seconds) * 60;
    const edited = changed();
    const bpm = edited ? Math.round(rate * 10) / 10 : check.bpm;
    const status = unclear || !edited ? kindOf(check) : classify(rate, check.age_months);
    $("#summary").innerHTML = `<div class="pill-row">
        ${pill(status)}
        <span class="sub">${t("mark_count", { n: marks.length })}</span></div>
      ${edited ? `<p class="label">${t("your_count")}</p>` : ""}${measurement(bpm, check.age_months)}`;
    canvas.setAttribute("aria-label",
      plain("chart_label", { n: marks.length }) + (editable ? `. ${plain("chart_keys")}` : ""));
    if (editable) { $("#save").disabled = !edited; $("#undo").disabled = !past.length; }
  };
  const chart = new BreathChart(canvas, check, {
    editable,
    onToggle(time, existing) {
      if (existing === null && chart.isFlagged(time)) {
        message.innerHTML = notice("info", t("flagged_tap"));
        return;
      }
      message.innerHTML = "";
      past.push(marks);
      marks = existing === null ? [...marks, time].sort((a, b) => a - b) : marks.filter((mark) => mark !== existing);
      chart.setMarks(marks);
      draw();
    },
  });
  draw();
  if (editable) {
    $("#undo").onclick = () => { marks = past.pop(); chart.setMarks(marks); message.innerHTML = ""; draw(); };
    $("#save").onclick = async () => {
      $("#save").disabled = true;
      message.innerHTML = notice("info", t("saving"));
      try {
        state.record = await api.saveCorrection(check.checkId, marks);
        if (!message.isConnected) return;
        render(); // redraw from what the server stored
        $("#message").innerHTML = notice("ok", t("correction_saved"));
        $("#message").scrollIntoView({ block: "center" });
      } catch {
        if (!message.isConnected) return;
        message.innerHTML = notice("warn", t("correction_failed"));
        $("#save").disabled = false;
      }
    };
  }
  return () => chart.destroy();
});

// ---------- Village checks (ASHA) ----------
function villageChecks() {
  showMode("asha");
  const { village } = settings();
  const top = `${backLink("#/record?mode=asha")}${heading("village_title")}`;
  if (!village) {
    main.innerHTML = `${top}${notice("info", t("village_missing"))}${link("primary", "settings", "settings", "#/settings")}`;
    return undefined;
  }
  let alive = true;
  main.innerHTML = `${top}<p class="lead">${esc(village)}</p>${notice("info", `<p>${t("names_local")}</p><p>${t("village_note")}</p>`)}
    <div id="message"></div><div class="stack" id="list"><p class="lead center" role="status">${t("loading")}</p></div>`;
  const list = $("#list");

  const item = (check) => {
    const kind = kindOf(check);
    return `<li class="card">${check.name ? `<h2 class="check-name">${esc(check.name)}</h2>` : ""}<p class="check-top"><span>${esc(formatTime(check.createdAt))}</span>
        <span>${t("d_age_value", { n: check.age_months })}</span></p>
      <div class="pill-row">${pill(kind)}${kind === "INCONCLUSIVE" ? "" : `<p class="check-rate"><strong>${esc(check.bpm)}</strong>${t("bpm")}</p>`}</div>
      ${check.corrected ? `<p class="check-corrected">${icon("check")}${t("corrected_by_asha")}</p>` : ""}</li>`;
  };
  /** The list does not say which counts were corrected, so ask for each check. */
  const findCorrected = async (checks) => {
    const waiting = [...checks];
    const worker = async () => {
      while (alive && waiting.length) {
        const check = waiting.shift();
        try { check.corrected = (await api.getResult(check.checkId)).corrected === true; } catch { check.corrected = null; }
      }
    };
    await Promise.all(Array.from({ length: VILLAGE_LOOKUPS }, worker));
  };
  const load = async () => {
    let checks;
    try {
      checks = (await api.getVillageCases(village)).cases;
    } catch (error) {
      if (!alive) return;
      list.innerHTML = button("primary", "redo", "try_again", 'id="again"');
      $("#again").onclick = () => { $("#message").innerHTML = ""; load(); };
      showProblem($("#message"), errorText(error, "load_failed"));
      return;
    }
    if (!alive) return;
    for (const check of checks) check.name = childNames.get(check.checkId); // "" for a check from another phone
    if (!checks.length) {
      list.innerHTML = `<div class="empty">${icon("list")}<h2>${t("village_empty")}</h2><p>${t("village_empty_sub")}</p></div>`;
      return;
    }
    list.innerHTML = `${button("primary", "download", "download_csv", 'id="download" disabled')}
      ${checks.some((check) => check.name) ? `<p class="hint">${t("csv_names")}</p>` : ""}
      <div id="corrected" role="status"><p class="hint">${t("village_looking")}</p></div>
      <p class="label">${t("village_count", { n: checks.length })}</p><ul class="checks">${checks.map(item).join("")}</ul>
      ${checks.length >= VILLAGE_MAX ? notice("info", t("village_limit", { n: checks.length })) : ""}`;
    await findCorrected(checks);
    if (!alive) return;
    $(".checks", list).innerHTML = checks.map(item).join("");
    $("#corrected").innerHTML = checks.some((check) => check.corrected === null) ? notice("warn", t("village_unsure")) : "";
    $("#download").disabled = false;
    $("#download").onclick = () => {
      download(csvName(village), villageCsv(village, checks));
      $("#message").innerHTML = notice("ok", t("downloaded"));
    };
  };
  load();
  return () => { alive = false; };
}

// ---------- Family ----------
const alarm = new Alarm();

function family(params) {
  showMode("ghar");
  const shared = params.get("home");
  if (shared) store.set("familyCode", shared);
  // A Home Screen app on iPhone starts with empty storage: without the link it would make up a
  // new family, and alerts for it would never come.
  const lostLink = push.homeScreenApp() && !store.get("familyCode", null);
  const code = shared || store.get("familyCode", null) || householdCode();
  const url = `${location.origin}${location.pathname}#/family?home=${encodeURIComponent(code)}`;
  // "Add to Home Screen" saves this address, so it must contain the family.
  if (push.needsHomeScreen()) history.replaceState(null, "", url);
  const release = keepAwake();
  let alive = true;
  let ringing = null;
  let drawn = null;

  main.innerHTML = `${backLink("#/")}${heading("family_title")}<p class="lead">${t("family_lead")}</p>
    <div id="connection" role="status"></div><div id="latest" aria-live="assertive"></div>
    <div id="push" role="status"></div><div id="alerts"></div>
    <section class="card"><h2>${t("share_title")}</h2><p>${t("share_lead")}</p>
      <p class="link-box">${esc(url)}</p>${button("secondary", "share", "share", 'id="share"')}
      <div id="shared" role="status"></div></section>`;

  const drawAlerts = () => {
    $("#alerts").innerHTML = alarm.enabled ? notice("ok", t("alerts_active"))
      : button("secondary", "bell", "alerts_on", 'id="enable"');
    if (!alarm.enabled) {
      $("#enable").onclick = async () => { await alarm.enable().catch(() => {}); if (alive) drawAlerts(); };
    }
  };
  const drawPush = (state, problem = "") => {
    const text = { on: ["ok", "push_active"], denied: ["warn", "push_denied"],
      iphone: ["info", "push_iphone"], unsupported: ["info", "push_unsupported"] }[state];
    $("#push").innerHTML = problem + (text ? notice(text[0], t(text[1]))
      : button("primary", "bell", "push_on", 'id="push-on"') + `<p class="hint">${t("push_on_sub")}</p>`);
    if (text) return;
    $("#push-on").onclick = async () => {
      $("#push-on").disabled = true;
      $("#push .hint").innerHTML = t("push_wait");
      let next = "off";
      let failure = "";
      try { next = await push.turnOn(code); } catch (error) {
        console.warn("push", error);
        failure = notice("warn", errorText(error, "push_failed"));
      }
      if (alive) drawPush(next, failure);
    };
  };
  if (lostLink) $("#push").innerHTML = notice("warn", t("push_iphone_link"));
  else push.currentState(code).then((state) => { if (alive) drawPush(state); });
  $("#share").onclick = async () => {
    try {
      if (navigator.share) await navigator.share({ title: "GINO", url });
      else { await navigator.clipboard.writeText(url); $("#shared").innerHTML = notice("ok", t("copied")); }
    } catch { getSelection().selectAllChildren($(".link-box", main)); } // select it, ready to copy by hand
  };

  const draw = (cases) => {
    // A FAST result stays red until someone taps "seen", even if a later retake says otherwise.
    const seen = store.get("familySeen", []);
    const unseen = cases.find((c) => c.classification === "FAST" && !seen.includes(c.checkId)
      && Date.now() - Date.parse(c.createdAt) < FAMILY_ALERT_MS);
    const check = unseen ?? cases[0];
    const signature = `${check?.checkId}|${Boolean(unseen)}`;
    if (signature === drawn) return;
    drawn = signature;
    document.body.classList.toggle("alarm", Boolean(unseen));
    if (!check) {
      $("#latest").innerHTML = `<div class="empty">${icon("wave")}<h2>${t("family_empty")}</h2>
        <p>${t("family_empty_sub")}</p></div>`;
      return;
    }
    const seenButtons = `<div class="actions">${callButton()}${button("secondary", "check", "seen", 'id="seen"')}</div>`;
    $("#latest").innerHTML = `<p class="label">${t(unseen ? "alert" : "latest")}<span>${esc(formatTime(check.createdAt))}</span></p>
      ${unseen ? resultCard(check, "h2") + seenButtons
    : dangerFirst(check) ? dangerSigns() + resultCard(check, "h2") : resultCard(check, "h2") + dangerSigns()}${helpLinks(check, { from: "family" })}`;
    if (!unseen) { ringing = null; alarm.stop(); return; }
    if (ringing !== unseen.checkId) { ringing = unseen.checkId; alarm.start(); }
    $("#seen").onclick = () => {
      store.set("familySeen", [...seen, unseen.checkId].slice(-100));
      draw(cases);
    };
  };
  (async () => {
    while (alive) {
      try {
        const { cases } = await api.getFamilyCases(code);
        if (!alive) return;
        $("#connection").innerHTML = "";
        draw(cases);
      } catch {
        if (!alive) return;
        $("#connection").innerHTML = notice("warn", t("family_offline"));
      }
      await wait(FAMILY_POLL_MS);
    }
  })();
  drawAlerts();
  return () => { alive = false; alarm.stop(); release(); document.body.classList.remove("alarm"); };
}

// ---------- Shell ----------
const SCREENS = {
  "/": [home, "home_title"], "/settings": [settingsScreen, "settings"], "/record": [record, "step_record"],
  "/camera": [cameraScreen, "camera_title"], "/count": [count, "counting"], "/result": [result, "step_result"],
  "/breaths": [breaths, "breaths_title"], "/family": [family, "family_title"], "/village": [villageChecks, "village_title"],
  "/helper": [helper, "helper_title"], "/get-help": [getHelp, "get_help"],
};
let cleanup;

function render() {
  cleanup?.();
  cleanup = undefined;
  const [path, query] = location.hash.slice(1).split("?");
  const [screen, title] = SCREENS[path] ?? SCREENS["/"];
  document.title = `${plain(title)} – GINO`;
  window.scrollTo(0, 0);
  showMode(null);
  cleanup = screen(new URLSearchParams(query));
}

/** Render and tell screen readers where they are. */
function arrive() {
  render();
  $("h1", main)?.focus({ preventScroll: true });
}

function go(hash, replace = false) {
  if (!replace) { location.hash = hash; return; }
  history.replaceState(null, "", hash);
  queueMicrotask(arrive); // after the current screen has finished starting
}

function drawShell() {
  const names = { both: "हि+En", hi: "हिन्दी", en: "English" };
  $("#langs").setAttribute("aria-label", plain("language"));
  $("#langs").innerHTML = Object.entries(names).map(([lang, name]) =>
    `<button type="button" data-set-lang="${lang}" aria-pressed="${lang === getLang()}">${name}</button>`).join("");
  $("#settings-link").innerHTML = icon("settings");
  $("#settings-link").setAttribute("aria-label", plain("settings"));
  $("#skip").innerHTML = t("skip");
  $("#footer").innerHTML = `<p>${t("footer")}</p>`;
}

function setLang(lang) {
  document.documentElement.dataset.lang = lang;
  document.documentElement.lang = lang === "en" ? "en" : "hi";
  store.set("lang", lang);
  drawShell();
}

// Language changes only swap which text is visible, so a recording or form is never lost.
$("#langs").onclick = (event) => {
  const lang = event.target.closest("[data-set-lang]")?.dataset.setLang;
  if (!lang) return;
  setLang(lang);
  $(`[data-set-lang=${lang}]`).focus();
};
document.addEventListener("click", (event) => {
  const target = event.target.closest("[data-focus]");
  if (target) { event.preventDefault(); $(`#${target.dataset.focus}`)?.focus(); }
});
$("#skip").onclick = (event) => { event.preventDefault(); main.focus(); };
window.addEventListener("hashchange", arrive);

setLang(store.get("lang", "both"));
render();
