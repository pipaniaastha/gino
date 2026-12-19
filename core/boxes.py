"""The chest boxes: where in the picture to count, and the motion inside them."""
import cv2
import numpy as np

from core.motion import TARGET_FPS, WIDTH, extract_motion

GUIDE = (0.12, 0.24, 0.88, 0.80)  # left, top, right, bottom: .guide in web/styles.css
VIEW_SHAPE = 3 / 4  # the app's camera view, width / height


def chest_boxes(width, height):
    """Two boxes (left, top, right, bottom), as fractions of the frame.

    The first is the app's guide box, drawn on the central 3:4 part of the picture.
    The second has the same shape measured on the whole picture. If the picture is
    itself about 3:4 these are the same, so the second is a larger guide box instead.
    """
    across = min(1, VIEW_SHAPE * height / width)
    down = min(1, width / VIEW_SHAPE / height)

    def in_view(margin):
        left, top, right, bottom = GUIDE
        return (0.5 + (left - margin - 0.5) * across, 0.5 + (top - margin - 0.5) * down,
                0.5 + (right + margin - 0.5) * across, 0.5 + (bottom + margin - 0.5) * down)

    return in_view(0), GUIDE if across < 0.8 else in_view(0.12)


def crop(gray, box):
    """The box, shrunk to about the number of pixels v2 uses for a whole picture."""
    height, width = gray.shape
    left, top, right, bottom = box
    part = gray[round(top * height):round(bottom * height), round(left * width):round(right * width)]
    new_width = WIDTH if part.shape[1] > 1.3 * part.shape[0] else WIDTH * 3 // 4
    size = (new_width, round(part.shape[0] * new_width / part.shape[1]))
    return cv2.resize(part, size, interpolation=cv2.INTER_AREA if part.shape[1] >= new_width
                      else cv2.INTER_LINEAR)


def mask_in_box(mask, box):
    """Mask rectangles (x, y, w, h as fractions of the frame), as fractions of the box."""
    left, top, right, bottom = box
    out = []
    for x, y, w, h in mask or []:
        x0, x1 = (np.clip((v - left) / (right - left), 0, 1) for v in (x, x + w))
        y0, y1 = (np.clip((v - top) / (bottom - top), 0, 1) for v in (y, y + h))
        if x1 > x0 and y1 > y0:
            out.append((x0, y0, x1 - x0, y1 - y0))
    return out


def box_motions(video_path, max_seconds=60, mask=None, grid=16):
    """Optical flow inside each chest box. The video is read once."""
    cap = cv2.VideoCapture(str(video_path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not fps > 0:
            raise ValueError(f"cannot read video: {video_path}")
        step, frames, boxes = max(1, round(fps / TARGET_FPS)), ([], []), None
        for i in range(int(round(max_seconds * fps))):
            if not cap.grab():
                break
            if i % step:
                continue
            ok, frame = cap.retrieve()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            boxes = boxes or chest_boxes(gray.shape[1], gray.shape[0])
            for kept, box in zip(frames, boxes):
                kept.append(crop(gray, box))
    finally:
        cap.release()
    if not boxes:
        raise ValueError(f"video has no frames: {video_path}")
    return [extract_motion(np.stack(f), fps / step, (grid,), mask_in_box(mask, box))
            for f, box in zip(frames, boxes)]
