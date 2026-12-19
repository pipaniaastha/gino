# Stress test: v2 and v3 on 120 synthetic clips

Run once, after v3 was adopted and pushed (commit 422d36b). Nothing was changed afterwards. The clips are drawn by a script and contain no person: see `docs/stress_set.md`. They show how the counter copes with difficult scenes. They say nothing about accuracy on children.

## Result in short

- **Far fewer dangerous errors.** Fast clips called NOT_FAST fell from 27 of 54 with v2 to 6 of 54 with v3. Neither version called a slow clip FAST.
- **But not more fast breathing found.** Both versions flagged 25 of 54 fast clips. v3 mostly turns wrong answers into no answer, and 33.3% of all clips now get none (v2: 4.2%).
- **When v3 does answer, it is more often right.** 87.5% of its answers are within 2 breaths/min (v2: 60.9%).
- **Easy scenes are solved by both.** With no challenge, or with only flicker, a clock or a cloth over part of the chest, both answered every clip within 2.
- **Movement is the hard part.** A second moving object or a swaying phone causes nearly all the trouble. With sway, v3 gave no answer for 60.5% of clips. With a second moving object it was still wrong by more than 5 in 9 of its 34 answers.
- **The box matters.** When the chest crossed the edge of the guide box, v3 was off by more than 5 in 3 of 7 answers, against 7 of 73 when it was inside. Those are only 12 clips.

For users this means: rest the phone on something, keep other people's hands and bodies still or out of the box, and fill the box with the chest.

## How to read this

- "Fast" uses the plain WHO/SAANS cut-off. "Flagged" is FAST or BORDERLINE. Nine clips are within 2 of the cut-off.
- Average error and "more than 5 off" cover answered clips only. v3 answers fewer clips, and leaves out many hard ones, so compare these two with care.
- The scenes are harsh on purpose: 108 of the 120 clips have at least one challenge, and in 37 the other object moves further than the chest.
- Before the run, the header and first 4 rows of the labels and part of the generator script had been seen by accident. No clip had been opened or counted, and nothing in v3 uses it.

## Everything, and by position of the chest

| Clips | Version | Fast called NOT_FAST | Fast flagged | Not fast called FAST | No answer | Average error | Within 2, of answered | More than 5 off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| All (120) | v2 | 27 of 54 | 46.3% (25/54) | 0 of 66 | 4.2% | 12.19 | 60.9% (70/115) | 44 |
| All (120) | v3 | 6 of 54 | 46.3% (25/54) | 0 of 66 | 33.3% | 4.07 | 87.5% (70/80) | 10 |
| Chest inside the guide box (108) | v2 | 24 of 48 | 47.9% (23/48) | 0 of 60 | 3.7% | 11.85 | 62.5% (65/104) | 38 |
| Chest inside the guide box (108) | v3 | 5 of 48 | 50.0% (24/48) | 0 of 60 | 32.4% | 3.57 | 90.4% (66/73) | 7 |
| Chest crossing its edge (12) | v2 | 3 of 6 | 33.3% (2/6) | 0 of 6 | 8.3% | 15.36 | 45.5% (5/11) | 6 |
| Chest crossing its edge (12) | v3 | 1 of 6 | 16.7% (1/6) | 0 of 6 | 41.7% | 9.30 | 57.1% (4/7) | 3 |

## Per challenge

A clip with several challenges counts in each of them.

| Clips | Version | Fast called NOT_FAST | Fast flagged | Not fast called FAST | No answer | Average error | Within 2, of answered | More than 5 off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none (12) | v2 | 0 of 3 | 100.0% (3/3) | 0 of 9 | 0.0% | 0.33 | 100.0% (12/12) | 0 |
| none (12) | v3 | 0 of 3 | 100.0% (3/3) | 0 of 9 | 0.0% | 0.37 | 100.0% (12/12) | 0 |
| distractor (64) | v2 | 22 of 32 | 28.1% (9/32) | 0 of 32 | 3.1% | 17.20 | 43.5% (27/62) | 35 |
| distractor (64) | v3 | 5 of 32 | 28.1% (9/32) | 0 of 32 | 46.9% | 7.43 | 73.5% (25/34) | 9 |
| sway (38) | v2 | 13 of 19 | 21.1% (4/19) | 0 of 19 | 13.2% | 22.35 | 27.3% (9/33) | 23 |
| sway (38) | v3 | 2 of 19 | 26.3% (5/19) | 0 of 19 | 60.5% | 8.53 | 73.3% (11/15) | 4 |
| flicker (34) | v2 | 4 of 15 | 73.3% (11/15) | 0 of 19 | 0.0% | 9.40 | 67.6% (23/34) | 11 |
| flicker (34) | v3 | 1 of 15 | 66.7% (10/15) | 0 of 19 | 32.4% | 2.90 | 91.3% (21/23) | 2 |
| occlusion (35) | v2 | 5 of 15 | 60.0% (9/15) | 0 of 20 | 2.9% | 9.67 | 70.6% (24/34) | 10 |
| occlusion (35) | v3 | 2 of 15 | 46.7% (7/15) | 0 of 20 | 31.4% | 4.18 | 87.5% (21/24) | 3 |
| clock (25) | v2 | 5 of 11 | 54.5% (6/11) | 0 of 14 | 0.0% | 11.88 | 64.0% (16/25) | 9 |
| clock (25) | v3 | 2 of 11 | 45.5% (5/11) | 0 of 14 | 24.0% | 7.91 | 78.9% (15/19) | 4 |

## Clips with one challenge only

| Clips | Version | Fast called NOT_FAST | Fast flagged | Not fast called FAST | No answer | Average error | Within 2, of answered | More than 5 off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| distractor (19) | v2 | 9 of 11 | 18.2% (2/11) | 0 of 8 | 0.0% | 19.63 | 31.6% (6/19) | 13 |
| distractor (19) | v3 | 2 of 11 | 27.3% (3/11) | 0 of 8 | 42.1% | 6.85 | 72.7% (8/11) | 3 |
| sway (10) | v2 | 2 of 4 | 50.0% (2/4) | 0 of 6 | 20.0% | 14.88 | 37.5% (3/8) | 4 |
| sway (10) | v3 | 0 of 4 | 50.0% (2/4) | 0 of 6 | 50.0% | 0.58 | 100.0% (5/5) | 0 |
| flicker (7) | v2 | 0 of 4 | 100.0% (4/4) | 0 of 3 | 0.0% | 0.29 | 100.0% (7/7) | 0 |
| flicker (7) | v3 | 0 of 4 | 100.0% (4/4) | 0 of 3 | 0.0% | 0.31 | 100.0% (7/7) | 0 |
| occlusion (9) | v2 | 0 of 2 | 100.0% (2/2) | 0 of 7 | 0.0% | 0.22 | 100.0% (9/9) | 0 |
| occlusion (9) | v3 | 0 of 2 | 100.0% (2/2) | 0 of 7 | 0.0% | 0.24 | 100.0% (9/9) | 0 |
| clock (6) | v2 | 0 of 2 | 100.0% (2/2) | 0 of 4 | 0.0% | 0.33 | 100.0% (6/6) | 0 |
| clock (6) | v3 | 0 of 2 | 100.0% (2/2) | 0 of 4 | 0.0% | 0.37 | 100.0% (6/6) | 0 |

## Kinds of distractor

| Clips | Version | Fast called NOT_FAST | Fast flagged | Not fast called FAST | No answer | Average error | Within 2, of answered | More than 5 off |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| breathing (31) | v2 | 11 of 18 | 33.3% (6/18) | 0 of 13 | 3.2% | 15.73 | 46.7% (14/30) | 16 |
| breathing (31) | v3 | 3 of 18 | 38.9% (7/18) | 0 of 13 | 35.5% | 6.76 | 75.0% (15/20) | 5 |
| rocking (33) | v2 | 11 of 14 | 21.4% (3/14) | 0 of 19 | 3.0% | 18.58 | 40.6% (13/32) | 19 |
| rocking (33) | v3 | 2 of 14 | 14.3% (2/14) | 0 of 19 | 57.6% | 8.39 | 71.4% (10/14) | 4 |

9 clips are within 2 of the cut-off.

| Version | Truth | FAST | BORDERLINE | NOT_FAST | INCONCLUSIVE |
| --- | --- | --- | --- | --- | --- |
| v2 | fast | 22 | 3 | 27 | 2 |
| v2 | not fast | 0 | 2 | 61 | 3 |

| ok | borderline | methods_disagree |
| --- | --- | --- |
| 110 | 5 | 5 |

| Version | Truth | FAST | BORDERLINE | NOT_FAST | INCONCLUSIVE |
| --- | --- | --- | --- | --- | --- |
| v3 | fast | 22 | 3 | 6 | 23 |
| v3 | not fast | 0 | 2 | 47 | 17 |

| ok | methods_disagree | borderline |
| --- | --- | --- |
| 75 | 40 | 5 |

Show the tables again: `python eval/stress_test.py --report`.
