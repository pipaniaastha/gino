"""Video reading and optical-flow motion extraction."""
from dataclasses import dataclass

import cv2
import numpy as np

WIDTH = 320
TARGET_FPS = 10
MASK_MARGIN = 0.03  # optical flow smears motion this far (fraction of frame) past a mask


@dataclass
class Motion:
    cells: dict  # {grid: array (frames - 1, grid, grid, 2)}, (dx, dy) in px per frame
    usable: dict  # {grid: bool array (grid, grid)}, False at frame edges and under the mask
    fps: float
    n_frames: int
    brightness: float  # mean gray level, 0-255


def read_frames(video_path, max_seconds=60):
    """Return (frames, fps): grayscale uint8 frames, 320 px wide, at about 10 fps."""
    cap = cv2.VideoCapture(str(video_path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not fps > 0:
            raise ValueError(f"cannot read video: {video_path}")
        step = max(1, round(fps / TARGET_FPS))
        frames = []
        for i in range(int(round(max_seconds * fps))):
            if not cap.grab():
                break
            if i % step:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                break
            height = round(frame.shape[0] * WIDTH / frame.shape[1])
            small = cv2.resize(frame, (WIDTH, height), interpolation=cv2.INTER_AREA)
            frames.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
    finally:
        cap.release()
    if not frames:
        raise ValueError(f"video has no frames: {video_path}")
    return np.stack(frames), fps / step


def apply_mask(frames, mask):
    """Paint the mask rectangles (x, y, w, h as fractions of the frame) a flat gray."""
    if not mask:
        return frames
    frames = frames.copy()
    height, width = frames.shape[1:]
    for x, y, w, h in mask:
        rows = slice(int(y * height), int(np.ceil((y + h) * height)))
        cols = slice(int(x * width), int(np.ceil((x + w) * width)))
        frames[:, rows, cols] = np.median(frames[0])
    return frames


def usable_cells(grid, mask):
    """Cells to trust: not on the frame edge (flow is unreliable there), not masked."""
    usable = np.zeros((grid, grid), dtype=bool)
    usable[1:-1, 1:-1] = True
    edges = np.arange(grid) / grid
    for x, y, w, h in mask or []:
        rows = (edges < y + h + MASK_MARGIN) & (edges + 1 / grid > y - MASK_MARGIN)
        cols = (edges < x + w + MASK_MARGIN) & (edges + 1 / grid > x - MASK_MARGIN)
        usable[np.ix_(rows, cols)] = False
    return usable


def extract_motion(frames, fps, grids=(16,), mask=None):
    """Dense optical flow between consecutive frames, averaged over grid cells."""
    brightness = float(frames.mean())
    frames = apply_mask(frames, mask)
    cells = {g: np.zeros((len(frames) - 1, g, g, 2), np.float32) for g in grids}
    for i in range(len(frames) - 1):
        flow = cv2.calcOpticalFlowFarneback(
            frames[i], frames[i + 1], None, 0.5, 3, 15, 3, 5, 1.2, 0)
        for g in grids:
            cells[g][i] = cv2.resize(flow, (g, g), interpolation=cv2.INTER_AREA)
    return Motion(cells, {g: usable_cells(g, mask) for g in grids}, fps, len(frames), brightness)
