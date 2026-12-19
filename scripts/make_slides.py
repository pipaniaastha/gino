"""Draw the slides for the demo video. They contain text and shapes only.

Usage: python scripts/make_slides.py        writes docs/video/*.png (1920 x 1080)

Needs Chrome or Edge. Figures come from README.md and eval/summary_v3.md.
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "video"
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            shutil.which("google-chrome"), shutil.which("chromium")]

# Same colours as web/styles.css.
STYLE = """
* { box-sizing: border-box; margin: 0; }
body { width: 1920px; height: 1080px; padding: 90px 120px; background: #f4f7fa; color: #17212b;
  font-family: "Segoe UI", "Noto Sans", sans-serif; font-size: 40px; line-height: 1.3;
  display: flex; flex-direction: column; }
h1 { font-size: 76px; line-height: 1.1; font-weight: 700; letter-spacing: -1px; }
.grow { flex: 1; display: flex; flex-direction: column; justify-content: center; }
.note { color: #4a5663; font-size: 30px; }
.blue { color: #14588f; }
"""

TITLE = """<style>body { background: #14588f; color: #fff; }
.mark { width: 300px; height: 300px; background: #fff; border-radius: 74px; padding: 24px; }
h1 { font-size: 128px; margin-top: 70px; } p { font-size: 48px; margin-top: 36px; }</style>
<div class="grow"><div class="mark">%s</div><h1>GINO — count every breath</h1>
<p>A phone web app that counts a child’s breaths and flags fast breathing.</p></div>"""

PROBLEM = """<style>.pair { display: grid; grid-template-columns: 1fr 1fr; gap: 100px; }
b { display: block; font-size: 190px; line-height: 1; letter-spacing: -5px; color: #b3261e; }
.pair p { font-size: 44px; margin-top: 26px; }
.sign { font-size: 48px; margin-top: 80px; padding-top: 44px; border-top: 3px solid #d5dde5; }</style>
<h1>Pneumonia is one of the biggest killers of young children</h1>
<div class="grow"><div class="pair">
<div><b>740,000</b><p>children under five died of it in 2019, worldwide</p></div>
<div><b>1 in 6</b><p>deaths of children under five in India (16.3%)</p></div></div>
<p class="sign">An early sign needs no equipment: <strong>breathing too fast.</strong></p></div>
<p class="note">Sources: WHO, Pneumonia in children fact sheet. India: SAANS 2025 Guidance Note, Ministry of Health and Family Welfare.</p>"""

RESULTS = """<style>.pair { display: flex; align-items: center; gap: 70px; }
.side b { display: block; font-size: 300px; line-height: 0.95; letter-spacing: -12px; }
.side { flex: none; } .side p { font-size: 42px; margin-top: 16px; } .old b { color: #4a5663; } .new b { color: #14588f; }
.what { flex: 1; font-size: 52px; padding-left: 70px; border-left: 3px solid #d5dde5; }
.limit { background: #fff6df; color: #3a2900; border-radius: 20px; padding: 30px 40px; font-size: 42px; margin-bottom: 40px; }</style>
<h1>Confident misses fell from 10 to 3</h1>
<div class="grow"><div class="pair">
<div class="side old"><b>10</b><p>First version (v2)</p></div>
<svg width="130" height="90" viewBox="0 0 130 90"><path d="M4 45h112M80 8l38 37-38 37" fill="none" stroke="#17212b" stroke-width="9"/></svg>
<div class="side new"><b>3</b><p>Current version (v3)</p></div>
<p class="what">of <strong>42</strong> fast-breathing children were wrongly told <strong>NOT FAST</strong></p></div></div>
<p class="limit"><strong>The limit:</strong> v3 still gave no answer for 23 of the 42.</p>
<p class="note">ICMH hospital, Bangladesh: 137 children, not used to build v3. Full report: eval/summary_v3.md</p>"""

SAFETY = """<style>ol { list-style: none; padding: 0; display: grid; gap: 34px; }
li { display: grid; grid-template-columns: 90px 1fr; align-items: center; gap: 36px; }
i { width: 90px; height: 90px; border-radius: 45px; background: #14588f; color: #fff; font: 700 48px "Segoe UI", sans-serif;
  display: grid; place-items: center; }
strong { display: block; font-size: 46px; line-height: 1.2; } span { font-size: 36px; color: #4a5663; }</style>
<h1>Five safety rules</h1><div class="grow"><ol>%s</ol></div>"""
RULES = [("It never diagnoses", "It reports a count, and whether that is fast for the age. It never says “pneumonia”."),
         ("NOT FAST is not reassurance", "Grey, never green: “This does not mean the child is well.”"),
         ("Danger signs every time", "If you see one, go to a health facility now, whatever the count."),
         ("It never guesses", "If the signal is weak or the counts disagree, it says so and asks for a new video."),
         ("Every breath is shown", "An ASHA worker can check each mark and correct the count.")]


def box(x, y, w, h, kicker, name, *lines, colour="#14588f"):
    text = "".join(f'<text x="{x + 28}" y="{y + 152 + 36 * i}" font-size="28" fill="#4a5663">{line}</text>'
                   for i, line in enumerate(lines))
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="#fff" stroke="{colour}" stroke-width="4"/>'
            f'<text x="{x + 28}" y="{y + 52}" font-size="26" font-weight="600" fill="{colour}">{kicker}</text>'
            f'<text x="{x + 28}" y="{y + 102}" font-size="38" font-weight="700" fill="#17212b">{name}</text>{text}')


def arrow(path, number, x, y, *lines, anchor="middle"):
    """An arrow with a numbered label. (x, y) is the centre of the number."""
    text = "".join(f'<text x="{x if anchor == "middle" else x + 36}" y="{y + (54 if anchor == "middle" else 9) + 32 * i}" '
                   f'font-size="26" text-anchor="{anchor}" fill="#17212b">{line}</text>' for i, line in enumerate(lines))
    return (f'<path d="{path}" fill="none" stroke="#17212b" stroke-width="4" marker-end="url(#head)"/>'
            f'<circle cx="{x}" cy="{y}" r="22" fill="#17212b"/><text x="{x}" y="{y + 9}" font-size="26" font-weight="700" '
            f'text-anchor="middle" fill="#fff">{number}</text>{text}')


def architecture():
    family = "#4a5663"
    drawing = "".join([
        box(0, 130, 290, 560, "PHONE", "GINO app", "Records 60 s", "in the browser", colour=family),
        box(520, 130, 370, 230, "AWS LAMBDA", "Function URL", "The API: gino-api"),
        box(520, 460, 370, 230, "AMAZON S3", "Video clip", "Deleted after", "counting"),
        box(1110, 130, 570, 230, "AMAZON DYNAMODB", "Results", "Counts and breath times, no video"),
        box(1110, 460, 570, 230, "AWS LAMBDA CONTAINER", "Breath counter", "gino-analyze: OpenCV, SciPy,", "no trained model"),
        arrow("M290 245H508", 1, 399, 205, "", "upload link"),
        arrow("M290 575H508", 2, 399, 535, "", "clip"),
        arrow("M890 575H1098", 3, 994, 535, "", "starts count"),
        arrow("M1395 460V372", 4, 1440, 411, "saves the result", anchor="start"),
        arrow("M890 245H1098", 6, 994, 205, "", "reads result"),
        box(520, 800, 520, 130, "AMAZON SNS", "Email to the family"),
        box(1110, 800, 570, 130, "WEB PUSH", "Alert on the family’s phone", colour=family),
        arrow("M1395 690V788", 5, 1440, 742, "if FAST at home", anchor="start"),
        '<path d="M1395 742H780V788" fill="none" stroke="#17212b" stroke-width="4" marker-end="url(#head)"/>',
    ])
    return ('<style>body { padding: 60px 120px 30px; } svg { margin: -50px 0 0 -3px; } svg text { font-family: "Segoe UI", sans-serif; }</style>'
            '<h1>How it works on AWS</h1><svg width="1686" height="940" viewBox="-3 0 1686 940"><defs>'
            '<marker id="head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            f'<path d="M0 0L10 5L0 10z" fill="#17212b"/></marker></defs>{drawing}</svg>')


def slides():
    rules = "".join(f"<li><i>{n}</i><div><strong>{a}</strong><span>{b}</span></div></li>"
                    for n, (a, b) in enumerate(RULES, 1))
    return {"1_title": TITLE % (ROOT / "web" / "icon.svg").read_text(encoding="utf-8"), "2_problem": PROBLEM,
            "3_architecture": architecture(), "4_results": RESULTS, "5_safety": SAFETY % rules}


def main():
    browser = next((b for b in BROWSERS if b and Path(b).exists()), None)
    if not browser:
        raise SystemExit("Chrome or Edge is needed to draw the slides.")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        for name, body in slides().items():
            page = Path(folder) / f"{name}.html"
            page.write_text(f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><style>{STYLE}</style><body>{body}</body></html>',
                            encoding="utf-8")
            subprocess.run([browser, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=1",
                            f"--user-data-dir={folder}/profile", "--window-size=1920,1080",
                            f"--screenshot={OUT / (name + '.png')}", page.as_uri()], check=True, capture_output=True)
    print(f"Saved {len(slides())} slides to {OUT}")


if __name__ == "__main__":
    main()
