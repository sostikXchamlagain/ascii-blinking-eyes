"""Video-to-ASCII frame processor with aspect-ratio correction, 3D gamma, and anti-flicker."""

import sys
import cv2
import numpy as np
from config import ASCII_CHARS, GAMMA


def load_video_frames(path: str, cols: int, cell_w: int, cell_h: int):
    """Load video frames and convert each frame into an array of ASCII character indices.

    Uses global 3rd-98th percentile contrast normalization across the whole video
    plus gamma curve so 3D skin contours stay rich instead of blowing out to flat '@@@'.
    """
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        print(f"Error: Could not open video '{path}'")
        sys.exit(1)

    source_fps = cap.get(cv2.CAP_PROP_FPS)
    if not source_fps or source_fps <= 1.0 or source_fps > 120.0:
        source_fps = 30.0

    raw_frames = []
    rows = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape

        # Adjust height for rectangular monospace character aspect ratio
        aspect_ratio = h / w
        rows = max(1, int(aspect_ratio * cols * (cell_w / cell_h)))

        small = cv2.resize(gray, (cols, rows), interpolation=cv2.INTER_AREA)
        raw_frames.append(small.astype(np.float32))

    cap.release()

    if not raw_frames:
        print("Error: No frames found in video.")
        sys.exit(1)

    # Fixed contrast range for the whole video (prevents flickering & highlight blowout)
    stack = np.stack(raw_frames, axis=0)
    lo, hi = np.percentile(stack, 3), np.percentile(stack, 98)
    if hi - lo < 1e-5:
        hi = lo + 1.0

    ascii_frames = []
    num_chars = len(ASCII_CHARS) - 1

    for frame in raw_frames:
        normalized = np.clip((frame - lo) / (hi - lo), 0.0, 1.0)
        if GAMMA != 1.0:
            normalized = np.power(normalized, GAMMA)
        indices = (normalized * num_chars).astype(np.int32)
        ascii_frames.append(indices)

    return ascii_frames, rows, source_fps
