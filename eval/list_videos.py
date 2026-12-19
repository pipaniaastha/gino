"""List every AIR-400 video with its metadata, label file and split.

Usage: python eval/list_videos.py
"""
import csv
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "AIR_400"
SPLITS_CSV = ROOT / "eval" / "splits.csv"


def load_splits(path=SPLITS_CSV):
    with open(path, newline="") as f:
        return {row["subject"]: row["split"] for row in csv.DictReader(f)}


def split_for(subject, splits):
    """Subjects not named in splits.csv were downloaded later, so they are 'final'."""
    return splits.get(subject, "final")


def video_info(path):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise OSError(f"cannot open {path}")
        fps = cap.get(cv2.CAP_PROP_FPS)
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if fps <= 0 or frames <= 0:
            raise ValueError(f"bad metadata in {path}: fps={fps}, frames={frames}")
        return {
            "duration_s": round(frames / fps, 2),
            "fps": round(fps, 3),
            "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        }
    finally:
        cap.release()


def list_videos(data=DATA):
    """Return one dict per video, ordered by subject then video number."""
    splits = load_splits()
    rows = []
    for path in sorted(data.glob("S*/*.mp4"), key=lambda p: (p.parent.name, int(p.stem))):
        label = path.parent / "out" / f"{path.stem}.hdf5"
        subject = path.parent.name
        rows.append({
            "video_path": path.relative_to(ROOT).as_posix(),
            "subject": subject,
            "split": split_for(subject, splits),
            **video_info(path),
            "label_path": label.relative_to(ROOT).as_posix() if label.exists() else None,
        })
    return rows


def main():
    rows = list_videos()
    for r in rows:
        print(f"{r['video_path']:<26} {r['split']:<6} {r['duration_s']:>6.1f} s "
              f"{r['fps']:>5.1f} fps  {r['width']}x{r['height']}  {r['label_path'] or 'NO LABEL'}")
    print(f"{len(rows)} videos, {sum(r['label_path'] is None for r in rows)} without a label")


if __name__ == "__main__":
    main()
