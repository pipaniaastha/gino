# Synthetic stress-test set

**Held out. Do not run the counter on these clips, tune on them, or read the labels while working on `core/`, until Astha says so.**

120 videos made entirely by [`scripts/make_stress_set.py`](../scripts/make_stress_set.py). There is no real footage, recording or person in them. They show whether the counter copes with difficult scenes. They say nothing about its accuracy on children: that comes only from the AIR and Bangladesh datasets.

## Files

| What | Where |
| --- | --- |
| Clips (about 2.4 GB, git-ignored) | `data/stress/stress_001.mp4` to `stress_120.mp4` |
| Labels | `eval/stress_labels.csv` |
| Clean demo clips at 30, 45 and 60 breaths/min (git-ignored, not held out) | `data/demo/demo_30.mp4`, `demo_45.mp4`, `demo_60.mp4` |

To make them again:

```
pip install imageio-ffmpeg
python scripts/make_stress_set.py          # stress set and labels
python scripts/make_stress_set.py --demo   # demo clips
```

The seed is fixed, so the labels and scenes come out the same every time.

## The clips

- 65 s, 720 x 960 (the app's 3:4 view), 25 or 30 frames/s, H.264 at 2.5 Mbit/s (the app's setting), with mild camera noise.
- The "chest" is a rounded cushion, or the belly of a toy bear without a face, on patterned cloth. It is 170 to 377 px wide, and swells and lifts by 2 to 10 px with each breath.
- It lies wholly inside the app's guide box (`.guide`: inset 24% 12% 20%) in 108 clips and crosses the edge in 12.
- **Rate:** 20 to 80 breaths/min, with 60 of the 120 clips at 45 or more. The first 60 s hold exactly the labelled number of breaths. Within that, the rate drifts and breaths vary in depth by up to 15%, as real ones do.
- **Age:** 40 clips each for under 2, 2 to 11, and 12 to 59 months, chosen independently of the rate. By the WHO/SAANS cut-offs this gives 49 fast, 62 not fast and 9 within 2 breaths/min of the cut-off.

## Challenges

12 clips have none, 51 have one, and 57 have two to four combined.

| Name | Clips | What happens |
| --- | --- | --- |
| `distractor` | 64 | Another cushion, clear of the chest, rocks or "breathes" at 15 to 30/min, at least 4/min away from the chest's rate. It moves 0.5 to 3 times as far as the chest, and further than it in 37 clips. |
| `sway` | 38 | The whole picture drifts by several pixels and tilts slightly, like a hand-held phone. |
| `occlusion` | 35 | A cloth covers 20 to 40% of the chest's width, either throughout or sliding in for 8 to 20 s. It can also hide part of a distractor. |
| `flicker` | 34 | Brightness pulses by 2 to 6% at 0.3 to 3 Hz, or jumps by up to 10% every few seconds like automatic exposure. |
| `clock` | 25 | A digital clock or a second hand ticks once a second, never over the chest. |

## Label columns

`rate` is the true number of breaths per minute in the first 60 s. `challenges` joins names with `+`, or is `none`. `chest_in_guide` is 1 when the chest is wholly inside the guide box. `chest_motion_px` is the typical largest movement in one breath. `distractor_strength` is the distractor's movement divided by the chest's.

## Limits

Real breathing is less regular, and real children move, cry and wear loose clothes. Real phones also refocus and drop frames. Treat a good score here as necessary, not sufficient.
