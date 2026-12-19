// Real web push, end to end: this computer's Chrome, its push service (Google) and dev_server.py.
// Usage: npm run push     Needs the internet. Opens two Chrome windows with temporary profiles.
const { spawn, execFileSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { chromium } = require("playwright-core");

const ROOT = path.resolve(__dirname, "../..");
const OUT = path.join(ROOT, "data", "web_tests");
const CLIPS = path.join(OUT, "clips");
const PYTHON = [".venv/Scripts/python.exe", ".venv/bin/python"].map((p) => path.join(ROOT, p)).find(fs.existsSync) || "python";
const BASE = "http://localhost:8767/";
const wait = (ms) => new Promise((done) => setTimeout(done, ms));
let failed = 0;
const ok = (name, pass, detail = "") => { if (!pass) failed += 1; console.log(pass ? "PASS" : "FAIL", name, pass ? "" : detail); };

async function until(test, ms) {
  for (const end = Date.now() + ms; Date.now() < end; await wait(500)) if (await test()) return true;
  return false;
}

const notifications = (page) => page.evaluate(async () => {
  const registration = await navigator.serviceWorker.getRegistration();
  return (await registration.getNotifications()).map(({ title, body }) => ({ title, body }));
});

/** A phone of its own family, with alerts turned on as a user would. */
async function phone(name) {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gino-push-"));
  const context = await chromium.launchPersistentContext(profile, {
    channel: "chrome", headless: false, viewport: { width: 375, height: 812 },
    ignoreDefaultArgs: ["--disable-background-networking", "--disable-component-extensions-with-background-pages"],
  });
  await context.grantPermissions(["notifications"], { origin: BASE });
  const page = context.pages()[0];
  await page.goto(`${BASE}#/family`);
  await page.click("#push-on");
  const on = await until(() => page.$("#push .notice-ok"), 90000);
  ok(`${name}: alerts turned on`, on, await page.textContent("#push"));
  await page.screenshot({ path: path.join(OUT, `push-${name}.png`), fullPage: true });
  return { page, close: async () => { await context.close(); fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5 }); } };
}

async function fastCheck(page) {
  await page.goto(`${BASE}#/record?mode=ghar`);
  await page.fill("#age", "24");
  await page.setInputFiles("#file", path.join(CLIPS, "fast.mp4"));
  await page.waitForSelector(".result-fast", { timeout: 120000 });
}

async function main() {
  if (!fs.existsSync(path.join(CLIPS, "fast.mp4"))) execFileSync(PYTHON, [path.join(__dirname, "make_clips.py"), CLIPS], { stdio: "inherit" });
  let log = "";
  const server = spawn(PYTHON, [path.join(ROOT, "scripts/dev_server.py"), "--port", "8767", "--https-port", "8768"]);
  for (const stream of [server.stdout, server.stderr]) stream.on("data", (text) => { log += text; });
  const open = [];
  try {
    if (!await until(() => fetch(BASE).then((r) => r.ok, () => false), 20000)) throw new Error(`dev_server.py did not start: ${log}`);
    const a = await phone("family-a"); open.push(a);
    const b = await phone("family-b"); open.push(b);
    await fastCheck(a.page);
    ok("family A gets the notification", await until(async () => (await notifications(a.page)).length === 1, 30000), log);
    const [shown] = await notifications(a.page);
    console.log(shown);
    ok("the text is Hindi and English", shown?.body.includes("please have a health worker check the child today") && shown.body.includes("आज ही"));
    await wait(5000);
    ok("family B gets nothing", (await notifications(b.page)).length === 0);

    await a.page.goto(`${BASE}#/family`);
    await a.page.waitForSelector("#push .notice-ok");
    ok("alerts are still on after coming back", true);
    await a.page.evaluate(async () => (await (await navigator.serviceWorker.getRegistration()).pushManager.getSubscription()).unsubscribe());
    await wait(5000);
    await fastCheck(a.page);
    ok("an unsubscribed phone is forgotten", await until(() => log.includes("0 sent, 1 expired, 0 failed"), 20000), log);
  } finally {
    for (const item of open) await item.close();
    server.kill();
  }
  console.log(log, failed ? `${failed} failed` : "all passed");
  process.exitCode = failed ? 1 : 0;
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
