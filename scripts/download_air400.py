"""Download selected AIR-400 subjects without fetching the whole 3.3 GB zip.

Usage:
    python scripts/download_air400.py --list
    python scripts/download_air400.py S01 S02 S03
    python scripts/download_air400.py --labels-only     (all subjects, no videos)

Files go to data/AIR_400/<subject>/ and existing complete files are skipped.
Dataset: https://github.com/michaelwwan/air-400
"""
import argparse
import io
import re
import shutil
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import requests

FILE_ID = "1EW4H0hr6MU5iZQl-gW-FIeW-IC17Puzs"  # AIR_400.zip on Google Drive
URL = f"https://drive.usercontent.google.com/download?id={FILE_ID}&export=download&confirm=t"
DEST = Path(__file__).resolve().parents[1] / "data" / "AIR_400"
CHUNK = 8 * 1024 * 1024
LABEL_CHUNK = 64 * 1024  # labels are tiny; do not pull neighbouring video bytes
MB = 1024 * 1024


class HttpFile(io.RawIOBase):
    """Read-only seekable file backed by HTTP range requests."""

    def __init__(self, url, retries=5):
        self.url, self.retries, self.pos = url, retries, 0
        self.session = requests.Session()
        self.size = None
        self._fetch(0, 0)

    def _fetch(self, start, end):
        for attempt in range(self.retries):
            try:
                r = self.session.get(
                    self.url, headers={"Range": f"bytes={start}-{end}"}, timeout=60
                )
                if r.status_code != 206:
                    raise OSError(f"expected HTTP 206, got {r.status_code}")
                if len(r.content) != end - start + 1:
                    raise OSError("short read")
                self.size = int(r.headers["Content-Range"].rsplit("/", 1)[1])
                return r.content
            except (requests.RequestException, OSError):
                if attempt == self.retries - 1:
                    raise
                time.sleep(2**attempt)

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        base = {io.SEEK_SET: 0, io.SEEK_CUR: self.pos, io.SEEK_END: self.size}[whence]
        self.pos = base + offset
        return self.pos

    def readinto(self, buf):
        end = min(self.pos + len(buf), self.size)
        if end <= self.pos:
            return 0
        data = self._fetch(self.pos, end - 1)
        buf[: len(data)] = data
        self.pos += len(data)
        return len(data)


def subject_path(name):
    """Map a zip entry to <subject>/<n>.mp4 or <subject>/out/<n>.hdf5, else None.

    The zip also holds unlabelled extras (original_videos/, vis_output/, __MACOSX/).
    """
    match = re.fullmatch(r"AIR_400/(S\d\d/(?:\d+\.mp4|out/\d+\.hdf5))", name)
    return Path(match[1]) if match else None


def keep_pairs(entries):
    """Drop videos that have no matching label file (S02 ships 20 of these)."""
    key = lambda p: (p.parts[0], p.stem)
    labelled = {key(p) for _, p in entries if p.suffix == ".hdf5"}
    return [(e, p) for e, p in entries if key(p) in labelled]


def list_subjects(entries):
    totals = defaultdict(lambda: [0, 0, 0])
    for info, rel in entries:
        row = totals[rel.parts[0]]
        row[0 if rel.suffix == ".mp4" else 1] += 1
        row[2] += info.file_size
    for subject, (videos, labels, size) in sorted(totals.items()):
        print(f"{subject}: {videos} mp4, {labels} hdf5, {size / MB:.0f} MB")


def download(archive, entries):
    total = sum(info.file_size for info, _ in entries)
    done = 0
    for i, (info, rel) in enumerate(entries, 1):
        target = DEST / rel
        skip = target.exists() and target.stat().st_size == info.file_size
        if not skip:
            target.parent.mkdir(parents=True, exist_ok=True)
            part = target.with_name(target.name + ".part")
            with archive.open(info) as src, open(part, "wb") as dst:
                shutil.copyfileobj(src, dst, MB)
            part.replace(target)  # zipfile has verified the CRC by now
        done += info.file_size
        state = "skip" if skip else "ok"
        print(f"[{i}/{len(entries)}] {done / total:4.0%} {state} {rel.as_posix()}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("subjects", nargs="*", help="for example S01 S02 S03")
    parser.add_argument("--list", action="store_true", help="show subjects and sizes only")
    parser.add_argument("--labels-only", action="store_true",
                        help="fetch only .hdf5 files (default: every subject)")
    args = parser.parse_args()
    if not (args.list or args.subjects or args.labels_only):
        parser.error("name at least one subject, or use --list or --labels-only")

    chunk = LABEL_CHUNK if args.labels_only else CHUNK
    archive = zipfile.ZipFile(io.BufferedReader(HttpFile(URL), chunk))
    entries = keep_pairs(
        [(e, p) for e in archive.infolist() if (p := subject_path(e.filename))]
    )
    if args.list:
        list_subjects(entries)
        return
    if args.labels_only:
        entries = [(e, p) for e, p in entries if p.suffix == ".hdf5"]
        args.subjects = args.subjects or sorted({p.parts[0] for _, p in entries})
    missing = set(args.subjects) - {p.parts[0] for _, p in entries}
    if missing:
        sys.exit(f"Not in the archive: {', '.join(sorted(missing))}")
    download(archive, [(e, p) for e, p in entries if p.parts[0] in args.subjects])


if __name__ == "__main__":
    main()
