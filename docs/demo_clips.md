# Demo clips

Synthetic clips of a drawn teddy bear, made by `scripts/make_demo_clips.py`. No child appears in them.

They show how the app behaves. They are **not** evidence of accuracy: see `eval/summary_v3.md` for results on real children.

The length of each breath varies by about 10%. A perfectly regular 60 per minute is INCONCLUSIVE, because GINO takes a steady one-second beat for an on-screen clock.

The phone sways, partly at 22 times a minute, like a hand or an adult's breathing. The earlier counter (v2) took that sway for breathing in the 60 per minute clip at 24 months and said 23, NOT_FAST. The current counter (v3) looks only inside the chest box.

| Clip | True rate | Age (months) | GINO count | Result | Expected |
| --- | --- | --- | --- | --- | --- |
| `teddy_30.mp4` | 30 | 6 | 30.1 | NOT_FAST | NOT_FAST |
| `teddy_30.mp4` | 30 | 24 | 30.1 | NOT_FAST | NOT_FAST |
| `teddy_45.mp4` | 45 | 6 | 45.1 | NOT_FAST | NOT_FAST |
| `teddy_45.mp4` | 45 | 24 | 45.1 | FAST | FAST |
| `teddy_60.mp4` | 60 | 6 | 60.1 | FAST | FAST |
| `teddy_60.mp4` | 60 | 24 | 60.1 | FAST | FAST |
