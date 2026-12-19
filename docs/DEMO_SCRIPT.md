# Demo video script

Target length **2:40**, limit 2:50. Voice-over is about 320 words, so speak at a normal pace.

**No real babies.** Use only the drawn teddy clips from `data/demo/` and the app itself. Do not show the AIR-400 or Bangladesh videos, not even blurred.

## Before filming

1. Make the clips: `pip install imageio-ffmpeg`, then `python scripts/make_demo_clips.py`.
2. Set up two phones, or two browser windows: one on the check screen, one on **Family screen**. Turn the sound on for the family phone.
3. Upload clips as video files. Filming a screen adds flicker.
4. Set the app to English. Switch to Hindi only for shot 7.
5. Shot 8 needs the AWS backend to be deployed. If it is not, use the fallback in the table.
6. In the AWS console, hide the account number, email addresses and any family code.

## Shots

| # | Time | On screen | Voice-over |
| --- | --- | --- | --- |
| 1 | 0:00–0:16 | Title "GINO", then the teddy breathing at 60 per minute | "Pneumonia is one of the biggest killers of children under five, in India and around the world. One of the first signs is simple: the child breathes too fast." |
| 2 | 0:16–0:32 | Someone counting with a watch, or a 60-second timer over the teddy | "Health workers check by counting breaths for a full minute, by eye. It is easy to lose count. And at home, most parents do not know what number is too fast." |
| 3 | 0:32–0:52 | App home, **Ghar mode**, set the age to 6 months, camera screen with the guide box | "GINO is a web app. There is nothing to install. Enter the child's age, keep the chest and belly inside the box, and record for sixty seconds. For this demo, our patient is a teddy bear." |
| 4 | 0:52–1:12 | Upload `teddy_60.mp4`, counting screen, then **Fast breathing — call now** with the danger signs | "GINO tracks tiny movements of the chest and counts each breath. Sixty a minute, at six months, is above the WHO limit of fifty. So it says: fast breathing, call now. It never says pneumonia. It does not diagnose." |
| 5 | 1:12–1:28 | Tap **Show every breath**. Scroll along the marks | "You do not have to trust a number. Every breath is marked, and an ASHA worker can correct the count with a tap." |
| 6 | 1:28–1:42 | The second phone, **Family screen**: the push alert appears and the screen sounds. Then the alert email. If push does not arrive, show the Family screen | "At the same moment, the family's other phone raises an alert, and an email goes out." |
| 7 | 1:42–1:58 | Switch to Hindi. Upload `teddy_30.mp4`: the grey **तेज़ साँस नहीं मिली** screen, danger signs on top | (in Hindi) "इसका मतलब यह नहीं कि बच्चा ठीक है। चिंता हो, तो स्वास्थ्य कार्यकर्ता को दिखाएँ।" (subtitle: "This does not mean the child is well. If you are worried, see a health worker.") |
| 8 | 1:58–2:14 | AWS console: the `gino` stack, the S3 bucket (empty), the DynamoDB record. Fallback: the architecture diagram in the README | "It runs on AWS in Mumbai. The clip goes to S3, Lambda counts the breaths, DynamoDB keeps the result, and SNS sends the alert email. The video is deleted right after counting." |
| 9 | 2:14–2:34 | Results slide: `docs/img/bangladesh_flagged.png` | "We tested on real clinic videos, and our first version missed too many children. So now we count only the chest. At a hospital it had not been built on, wrong all-clears fell from ten to three, out of forty-two. It still gave no answer for twenty-three. So GINO never says a child is fine." |
| 10 | 2:34–2:40 | GINO logo and the repository address | "GINO. Count every breath." |

## Say it right

- Say "fast breathing", never "pneumonia detected".
- Never call a NOT FAST result "safe", "healthy" or "normal".
- The teddy shows how the app works. It says nothing about accuracy, so do not present it as a test.
- Keep the results slide and its sentence. It is the most honest part of the video.
