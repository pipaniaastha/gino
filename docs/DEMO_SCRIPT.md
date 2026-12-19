# Demo video script

Target length **2:42**, limit 2:50. Speak at a normal pace.

**No real babies.** Use only the drawn teddy clips from `data/demo/`, the slides in `docs/video/` and the app itself. Do not show the AIR-400 or Bangladesh videos, not even blurred.

Live app: the address will be added here when it is deployed.

## Shots

| # | Time | On screen | Voice-over |
| --- | --- | --- | --- |
| 1 | 0:00–0:06 | Slide `1_title.png` | "This is GINO. It counts every breath." |
| 2 | 0:06–0:30 | Slide `2_problem.png` | "Pneumonia is one of the biggest killers of young children. In India, it causes about one in six deaths under five. One early sign is breathing too fast. But counting for a full minute by eye is hard, and most parents don't know what number is too fast." |
| 3 | 0:30–0:50 | Phone 1, live app: home, **Ghar mode**, age 6 months, then the camera with the guide box | "GINO is a web app, in Hindi and English. Enter the child's age, keep the chest and belly inside the box, and record for sixty seconds. For this demo, our patient is a teddy bear." |
| 4 | 0:50–1:08 | Phone 1: upload `teddy_60.mp4`, counting screen (cut the wait), then **Fast breathing — call now** | "It tracks the tiny movements of the chest. Sixty a minute, at six months, is above the limit of fifty. So it says: fast breathing, call now." |
| 5 | 1:08–1:20 | Phone 2, screen locked: the **web push alert** arrives. Tap it to open the Family screen | "At the same time, the family's other phone gets an alert, even with the app closed." |
| 6 | 1:20–1:32 | Phone 1: **Show every breath**, scroll along the marks | "Every breath it counted is marked, and an ASHA worker can correct the count." |
| 7 | 1:32–1:44 | Phone 1 in Hindi: the grey **तेज़ साँस नहीं मिली** screen from `teddy_30.mp4` | (in Hindi) "इसका मतलब यह नहीं कि बच्चा ठीक है। चिंता हो तो स्वास्थ्य कार्यकर्ता को दिखाएँ।" (subtitle: "This does not mean the child is well. If you are worried, see a health worker.") |
| 8 | 1:44–1:54 | Slide `5_safety.png` | "That is one of our five safety rules. GINO never diagnoses, and it never guesses." |
| 9 | 1:54–2:04 | Slide `3_architecture.png` | "It runs on AWS, with no servers to manage. The phone uploads to S3, and Lambda counts the breaths." |
| 10 | 2:04–2:16 | AWS console: **Lambda** `gino-analyze`, **DynamoDB** record in `gino-checks`, **S3** clips bucket, empty | "Here is the Lambda container, the saved result in DynamoDB, and the S3 bucket. It is empty, because each video is deleted after counting." |
| 11 | 2:16–2:37 | Slide `4_results.png` | "We tested on real clinic videos. At a hospital held out from development, confident misses fell from ten to three, of forty-two fast-breathing children. But it still gave no answer for twenty-three. GINO is a prototype, not a medical device." |
| 12 | 2:37–2:42 | Slide `1_title.png`, with the live address added in the video editor | "GINO. Count every breath." |

If push does not arrive in shot 5, show the open Family screen on phone 2 and say: "At the same time, the family's other phone shows an alert." Do not edit in a notification that did not arrive.

## What to record, in this order

**Prepare**

- [ ] Make the clips: `pip install imageio-ffmpeg`, then `python scripts/make_demo_clips.py`. Copy `teddy_60.mp4` and `teddy_30.mp4` to phone 1. Upload the files; filming a screen adds flicker.
- [ ] Phone 1: open the live app, set it to English, and share the family link from the **Family screen**.
- [ ] Phone 2: open that link in Chrome on Android and tap **Get alerts on this phone**.
- [ ] Do one full practice check with `teddy_60.mp4`. It warms up the backend and shows whether push arrives.
- [ ] On both phones: full battery, Do Not Disturb off on phone 2, no private notifications on screen.

**Record**

1. [ ] Phone 1, shot 3: home, Ghar mode, age, camera with the box. Point it at a teddy or an empty blanket, never a child.
2. [ ] Phones 1 and 2 at the same time, shots 4 and 5: upload `teddy_60.mp4`. Film phone 2 with another camera or use its screen recorder.
3. [ ] Phone 1, shot 6: Show every breath, from that same result.
4. [ ] AWS console, shot 10, straight after: Lambda, then the newest DynamoDB record, then the empty S3 bucket.
5. [ ] Phone 1, shot 7: switch to Hindi and upload `teddy_30.mp4`. Keep the full result until the danger signs have been seen.
6. [ ] Voice-over for all shots, in one sitting.
7. [ ] Put in the slides, then check the length: under 2:50.

**Hide in the AWS console and on the phones**

- [ ] The account number. It is in the top bar, and also **inside the S3 bucket name** (`gino-clips-<account>-ap-south-1`) and every ARN.
- [ ] The `family` code in the DynamoDB record and in the browser's address bar. Anyone who has it can see that family's results.
- [ ] Email addresses.

## Say it right

- Say "fast breathing", never "pneumonia detected".
- Never call a NOT FAST result "safe", "healthy" or "normal".
- The teddy shows how the app works. It says nothing about accuracy, so do not present it as a test.
- Keep the results slide and its limit line. It is the most honest part of the video.
