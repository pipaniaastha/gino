# v3 (chest box) next to v2

**v3, facility-held-out, post-hoc.** v3 was designed after the v2 final test, so it is not a replacement for that test. `summary_final.md` (v2) is unchanged.

## Result in short

- **Much better on the held-out hospital (ICMH).** Fast-breathing children called NOT_FAST fell from 10 to 3 of 42. Sensitivity on answered videos rose from 41.2% to 84.2%. Fewer videos went unanswered (34.3%, was 42.3%), and neither version gave a false FAST.
- **Adopted, against the pre-set rule.** v3 missed the specificity rule by one child told "count again". See "Decision and deviation" below.
- **Still not safe for reassurance.** On ICMH v3 flagged 16 of 42 fast-breathing children, missed 3 and gave no answer for 23.

| Rule, fixed before the run | v2 | v3 | Met |
| --- | --- | --- | --- |
| Fewer fast children called NOT_FAST | 10 | 3 | yes |
| Specificity not lower (answered videos, BORDERLINE counts as flagged) | 98.4% (61/62) | 97.2% (69/71) | **no** |

## Decision and deviation

- **The rule, fixed before the run** (`v3_choice.md`, commit e49b4e2): adopt v3 only if it calls fewer fast children NOT_FAST than v2 **and** its specificity is not lower than 98.4%, counted on answered videos with BORDERLINE as flagged. Otherwise keep v2.
- **What happened:** v3 passed the first part (3 against 10) and failed the second: 97.2% (69/71) against 98.4% (61/62). By the rule, v2 should have stayed.
- **Why it failed:** v3 called two not-fast children BORDERLINE, v2 one. The two breathe at 49.5 and 48 per minute and the cut-off is 50. "Count again" is the intended answer that close to the limit. If only FAST counts as an alarm, both versions have 100% specificity on ICMH.
- **The decision:** Astha adopted v3 on 19 Dec 2026, because missing fast breathing is the more dangerous error and v3 cuts it by more than two thirds.
- **This is a deviation.** The decision was made **after** seeing the ICMH results. The rule was not changed, it was overruled. Readers should give v3's ICMH figures less weight than a result that passed its own rule.

v3 now lives in `core/` (`analyze.py` and `boxes.py`). The code was moved, not changed: seven development videos gave the same counts as before.

## How to read this

- **Only the ICMH rows are a fair test of v3.** v3 was built on Community Clinic, Upazila Health Complex and AIR S01-S08, so its numbers there are optimistic.
- ICMH was run once with v3, after commit e49b4e2 fixed the code and the rule. Nothing was changed afterwards.
- ICMH was not untouched before that. v2 had been run on it, and 10 of v2's ICMH misses were examined earlier, for diagnosis only. This pointed to the problem v3 tries to solve.
- The numbers are small. The 95% ranges for sensitivity are 21.6-64.0% (v2) and 62.4-94.5% (v3). Those for specificity overlap almost completely.
- v2 and v3 answer different sets of videos, so "answered" figures are not measured on the same children. The "all" columns are.
- Development rows were computed from cached optical flow. Six videos were checked and gave the same counts as reading the video directly.

## What changed for the 42 fast-breathing children at ICMH

| v2 said | v3: flagged | v3: NOT_FAST | v3: INCONCLUSIVE |
| --- | --- | --- | --- |
| Flagged (7) | 6 | 0 | 1 |
| NOT_FAST (10) | 3 | 1 | 6 |
| INCONCLUSIVE (25) | 7 | 2 | 16 |

Of v2's 10 misses, most became INCONCLUSIVE rather than correct. Two of v3's three misses are children v2 gave no answer for. All three are still the same kind of error: a rhythm of 21 to 25 per minute when the true rate is 53 to 82.

## AIR S01-S08 and noise (development)

| Check | v2 | v3 |
| --- | --- | --- |
| Average error | 0.91 | 1.00 |
| No answer | 22.6% | 16.2% |
| False FAST at 1, 6 and 24 months | 0 | 0 |
| Noise clips answered (of 124) | 0 | 0 |

AIR S09-S10 was not used again.

## Tables

### Fast-breathing detection

| Videos | Version | Fast called NOT_FAST | Sensitivity, answered | Sensitivity, all | Specificity, answered | Specificity, all | Not fast called FAST |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **ICMH (held out)** | v2 | 10 of 42 | 41.2% (7/17) | 16.7% (7/42) | 98.4% (61/62) | 64.2% (61/95) | 0 |
| **ICMH (held out)** | v3 | 3 of 42 | 84.2% (16/19) | 38.1% (16/42) | 97.2% (69/71) | 72.6% (69/95) | 0 |
| Community Clinic (development) | v2 | 3 of 12 | 66.7% (6/9) | 50.0% (6/12) | 98.5% (64/65) | 70.3% (64/91) | 0 |
| Community Clinic (development) | v3 | 1 of 12 | 90.9% (10/11) | 83.3% (10/12) | 94.6% (70/74) | 76.9% (70/91) | 0 |
| Upazila Health Complex (development) | v2 | 7 of 30 | 65.0% (13/20) | 43.3% (13/30) | 91.1% (41/45) | 66.1% (41/62) | 1 |
| Upazila Health Complex (development) | v3 | 0 of 30 | 100.0% (20/20) | 66.7% (20/30) | 86.8% (46/53) | 74.2% (46/62) | 1 |
| All 332 (mixed, not a fair test of v3) | v2 | 20 of 84 | 56.5% (26/46) | 31.0% (26/84) | 96.5% (166/172) | 66.9% (166/248) | 1 |
| All 332 (mixed, not a fair test of v3) | v3 | 4 of 84 | 92.0% (46/50) | 54.8% (46/84) | 93.4% (185/198) | 74.6% (185/248) | 1 |

### Counting accuracy (answered videos)

| Videos | Version | Answered | Inconclusive | Average error | Median error | Within 2 | Within 5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **ICMH (held out)** | v2 | 79 of 137 | 42.3% | 8.45 | 1.00 | 67.1% | 69.6% |
| **ICMH (held out)** | v3 | 90 of 137 | 34.3% | 3.81 | 1.00 | 78.9% | 88.9% |
| Community Clinic (development) | v2 | 74 of 103 | 28.2% | 3.86 | 1.00 | 71.6% | 82.4% |
| Community Clinic (development) | v3 | 85 of 103 | 17.5% | 1.88 | 1.00 | 78.8% | 91.8% |
| Upazila Health Complex (development) | v2 | 65 of 92 | 29.3% | 5.97 | 1.00 | 67.7% | 76.9% |
| Upazila Health Complex (development) | v3 | 73 of 92 | 20.7% | 1.86 | 0.50 | 82.2% | 93.2% |
| All 332 (mixed, not a fair test of v3) | v2 | 218 of 332 | 34.3% | 6.15 | 1.00 | 68.8% | 76.1% |
| All 332 (mixed, not a fair test of v3) | v3 | 248 of 332 | 25.3% | 2.57 | 0.90 | 79.8% | 91.1% |

### ICMH, every result

| Version | Reference | FAST | BORDERLINE | NOT_FAST | INCONCLUSIVE |
| --- | --- | --- | --- | --- | --- |
| v2 | fast | 4 | 3 | 10 | 25 |
| v2 | not fast | 0 | 1 | 61 | 33 |
| v3 | fast | 15 | 1 | 3 | 23 |
| v3 | not fast | 0 | 2 | 69 | 24 |

### ICMH, every way of counting

| Version | BORDERLINE | Videos | Sensitivity | 95% CI | Specificity | 95% CI  |
| --- | --- | --- | --- | --- | --- | --- |
| v2 | flagged | answered | 41.2% (7/17) | 21.6-64.0% | 98.4% (61/62) | 91.4-99.7% |
| v2 | flagged | all | 16.7% (7/42) | 8.3-30.6% | 64.2% (61/95) | 54.2-73.1% |
| v2 | not flagged | answered | 23.5% (4/17) | 9.6-47.3% | 100.0% (62/62) | 94.2-100.0% |
| v2 | not flagged | all | 9.5% (4/42) | 3.8-22.1% | 65.3% (62/95) | 55.3-74.1% |
| v3 | flagged | answered | 84.2% (16/19) | 62.4-94.5% | 97.2% (69/71) | 90.3-99.2% |
| v3 | flagged | all | 38.1% (16/42) | 25.0-53.2% | 72.6% (69/95) | 62.9-80.6% |
| v3 | not flagged | answered | 78.9% (15/19) | 56.7-91.5% | 100.0% (71/71) | 94.9-100.0% |
| v3 | not flagged | all | 35.7% (15/42) | 23.0-50.8% | 74.7% (71/95) | 65.2-82.4% |

Reproduce: `python eval/v3_test.py --dev`, then `python eval/v3_report.py`. The ICMH run refuses to run twice.
