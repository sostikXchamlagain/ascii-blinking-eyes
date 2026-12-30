"""Procedural demo video generator for realistic shaded blinking eyes (with bindi).

Run this script once if you don't have your own assets/eyes.mp4 yet.
You can replace assets/eyes.mp4 anytime with any real close-up blinking eyes clip!
"""

import os
import math
import cv2
import numpy as np
from config import VIDEO_PATH


def _blink_curve(t: float) -> float:
    """Return eyelid openness in [0.0, 1.0] for normalized time t in [0, 1]."""
    # Natural double-blink cadence across a 4-second loop
    def single_blink(t_val: float, center: float, half_width: float) -> float:
        d = abs(t_val - center)
        if d >= half_width:
            return 1.0
        # Smooth cosine close & slightly slower open
        phase = d / half_width
        return 0.5 - 0.5 * math.cos(phase * math.pi)

    b1 = single_blink(t, 0.32, 0.065)
    b2 = single_blink(t, 0.72, 0.055)
    b3 = single_blink(t, 0.84, 0.050)
    return min(b1, b2, b3)


def _render_eye(canvas: np.ndarray, cx: float, cy: float, rx: float, ry: float,
                openness: float, mirror: int = 1):
    """Draw a shaded eye with upper/lower lids, lashes, iris, pupil, and catchlight."""
    h, w = canvas.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

    dx = (xx - cx) / rx
    dy = (yy - cy) / ry

    # Almond eye contour
    cur_ry = max(0.06, openness)
    # Upper & lower lid curves
    x_clamped = np.clip(dx, -1.0, 1.0)
    arch = np.sqrt(np.maximum(0.0, 1.0 - x_clamped * x_clamped))
    # Slight feline tilt
    tilt = -0.10 * mirror * x_clamped

    upper_lid = -cur_ry * (0.95 * arch + 0.12 * np.sin(x_clamped * math.pi)) + tilt
    lower_lid = (0.35 + 0.50 * cur_ry) * arch + tilt

    inside_eye = (np.abs(dx) <= 1.0) & (dy >= upper_lid) & (dy <= lower_lid)

    # Soft eye socket shadow around eye
    socket_dist = np.sqrt((dx * 0.82) ** 2 + ((dy + 0.15) * 0.75) ** 2)
    socket_shade = np.clip(1.0 - 0.28 * np.exp(-((socket_dist - 0.85) ** 2) / 0.25), 0.70, 1.0)
    canvas *= socket_shade

    # Sclera (bright white shaded gently at corners and under upper lid)
    sclera = 228.0 - 55.0 * (dx * dx) - 35.0 * np.clip(1.0 - (dy - upper_lid) * 2.2, 0.0, 1.0)
    sclera = np.clip(sclera, 85.0, 238.0)
    canvas[inside_eye] = sclera[inside_eye]

    # Iris & pupil
    iris_r = 0.44
    iris_cx = cx + mirror * 3.0
    iris_cy = cy - 2.0
    ir_dist = np.sqrt(((xx - iris_cx) / (rx * iris_r)) ** 2 + ((yy - iris_cy) / (rx * iris_r)) ** 2)

    in_iris = inside_eye & (ir_dist <= 1.0)
    # Dark brown/black iris with subtle limbal ring and radial glow
    iris_val = 28.0 + 42.0 * np.exp(-((ir_dist - 0.62) ** 2) / 0.06) - 18.0 * (ir_dist ** 3)
    iris_val = np.clip(iris_val, 8.0, 95.0)
    canvas[in_iris] = iris_val[in_iris]

    # Deep black pupil
    in_pupil = inside_eye & (ir_dist <= 0.42)
    canvas[in_pupil] = 5.0

    # Bright specular catchlight (eye sparkle)
    hl_x = iris_cx - rx * 0.14
    hl_y = iris_cy - rx * 0.12
    hl_dist = np.sqrt(((xx - hl_x) / (rx * 0.12)) ** 2 + ((yy - hl_y) / (rx * 0.11)) ** 2)
    in_hl = inside_eye & (hl_dist <= 1.0)
    canvas[in_hl] = np.maximum(canvas[in_hl], 252.0 * (1.0 - 0.35 * hl_dist[in_hl]))

    # Secondary tiny catchlight
    hl2_x = iris_cx + rx * 0.14
    hl2_y = iris_cy + rx * 0.10
    hl2_dist = np.sqrt(((xx - hl2_x) / (rx * 0.06)) ** 2 + ((yy - hl2_y) / (rx * 0.06)) ** 2)
    in_hl2 = inside_eye & (hl2_dist <= 1.0)
    canvas[in_hl2] = np.maximum(canvas[in_hl2], 225.0)

    # Dark kohl / eyeliner & eyelashes along upper and lower lids
    upper_band = (np.abs(dx) <= 1.08) & (np.abs(dy - upper_lid) <= 0.18 + 0.06 * (1.0 - openness))
    lower_band = (np.abs(dx) <= 1.02) & (np.abs(dy - lower_lid) <= 0.09)
    canvas[upper_band] = np.minimum(canvas[upper_band], 16.0)
    canvas[lower_band] = np.minimum(canvas[lower_band], 38.0)

    # Upper eyelid crease
    crease_y = upper_lid - 0.34 * arch - 0.12
    crease_band = (np.abs(dx) <= 1.05) & (np.abs(dy - crease_y) <= 0.08)
    canvas[crease_band] *= 0.68

    # Eyebrow arch above eye
    brow_x = (xx - (cx + mirror * 6.0)) / (rx * 1.28)
    brow_curve = -1.65 - 0.42 * np.cos(np.clip(brow_x, -1.0, 1.0) * math.pi * 0.65) + 0.18 * mirror * brow_x
    brow_thick = 0.22 * np.maximum(0.0, 1.0 - 0.65 * (brow_x ** 2))
    in_brow = (np.abs(brow_x) <= 1.05) & (np.abs(dy - brow_curve) <= brow_thick)
    canvas[in_brow] = np.minimum(canvas[in_brow], 20.0)


def generate_demo_video(output_path: str = VIDEO_PATH, width: int = 640, height: int = 360,
                        fps: int = 30, duration_sec: float = 4.0):
    """Generate a smooth shaded blinking-eyes MP4 clip."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    total_frames = int(fps * duration_sec)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)

    # Base face skin lighting (bright nose bridge & cheeks, soft vignette at edges)
    nx = (xx - width * 0.5) / (width * 0.5)
    ny = (yy - height * 0.52) / (height * 0.5)
    nose_highlight = 28.0 * np.exp(-((nx * 5.2) ** 2)) * np.exp(-(((ny - 0.25) * 1.5) ** 2))
    cheek_light = 18.0 * np.exp(-(((np.abs(nx) - 0.52) * 2.5) ** 2 + ((ny - 0.55) * 2.0) ** 2))
    vignette = 1.0 - 0.42 * (nx * nx * 0.7 + ny * ny * 0.5)
    base_skin = np.clip((188.0 + nose_highlight + cheek_light) * vignette, 35.0, 245.0)

    for i in range(total_frames):
        t = i / total_frames
        openness = _blink_curve(t)
        # Subtle natural breathing/head micro-motion
        dy_shift = math.sin(t * 2.0 * math.pi) * 2.5

        canvas = base_skin.copy()

        # Left and right eyes
        _render_eye(canvas, width * 0.30, height * 0.54 + dy_shift,
                    rx=width * 0.145, ry=height * 0.155, openness=openness, mirror=-1)
        _render_eye(canvas, width * 0.70, height * 0.54 + dy_shift,
                    rx=width * 0.145, ry=height * 0.155, openness=openness, mirror=1)

        # Small bindi between the eyebrows (just like in the video)
        bx, by = width * 0.50, height * 0.34 + dy_shift
        b_dist = np.sqrt((xx - bx) ** 2 + (yy - by) ** 2)
        canvas[b_dist <= 6.0] = 14.0

        # Smooth slightly so ASCII shading gradients look organic
        canvas = cv2.GaussianBlur(canvas, (5, 5), 1.2)
        frame_u8 = np.clip(canvas, 0, 255).astype(np.uint8)
        bgr = cv2.cvtColor(frame_u8, cv2.COLOR_GRAY2BGR)
        writer.write(bgr)

    writer.release()
    print(f"Demo blinking eyes video generated at: {output_path}")


if __name__ == "__main__":
    generate_demo_video()
