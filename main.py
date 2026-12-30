"""ASCII Blinking Eyes Visualizer (Pygame + OpenCV + NumPy).

Features:
- Auto-fits BOTH eyes, eyebrows, hair, and centered bindi cleanly in ANY window size
  (half-screen, custom resized, or fullscreen) — never crops edges!
- Exact bold pure-white ASCII symbol grid: " .:-=+*#%@" (dot-matrix reel look)
- Global 3-98 percentile contrast + balanced gamma (zero flicker)
- Particle scatter-to-face intro animation where symbols converge into the face
- Optional background music playback (assets/music.mp3)

Controls:
- ESC / Q : Quit
- F       : Toggle Fullscreen / Windowed (half-screen)
- SPACE   : Pause / Resume
- R       : Replay scatter-to-face intro animation
"""

import os
import sys
import random
import pygame
import numpy as np

from config import (
    VIDEO_PATH,
    MUSIC_PATH,
    ASCII_CHARS,
    COLS,
    FONT_NAME,
    FONT_BOLD,
    LINE_SPACING,
    FULLSCREEN,
    WINDOW_SCALE,
    TARGET_FPS,
    BG_COLOR,
    TEXT_COLOR,
    ENABLE_INTRO,
    INTRO_DURATION,
    INTRO_HOLD,
)
from ascii_processor import load_video_frames
from generate_demo_eyes import generate_demo_video


def ease_out_cubic(t: float) -> float:
    return 1.0 - (1.0 - t) ** 3


def find_monospace_font():
    preferred = [FONT_NAME, "Consolas", "Courier New", "DejaVu Sans Mono", "Menlo", "monospace"]
    for name in preferred:
        matched = pygame.font.match_font(name, bold=FONT_BOLD)
        if matched:
            return matched
    return None


def make_font(matched_path, size: int):
    if matched_path:
        return pygame.font.Font(matched_path, size)
    return pygame.font.SysFont(None, size, bold=FONT_BOLD)


def fit_layout(matched_path, target_w: int, target_h: int, cols: int, rows: int):
    """Find the largest crisp font size that fits the ENTIRE (cols x rows) grid inside (target_w x target_h).

    If the window is smaller than even the smallest readable font, returns a scale factor
    so the offscreen ASCII canvas scales smoothly to fit with zero cropping.
    """
    best = None
    for size in range(5, 22):
        f = make_font(matched_path, size)
        cw, ch = f.size("@")
        cw = max(1, cw)
        rh = max(1, int(ch * LINE_SPACING))
        if cw * cols <= target_w and rh * rows <= target_h:
            best = (f, cw, rh)
        elif best is not None:
            break

    if best is not None:
        font, cw, rh = best
        return font, cw, rh, False

    # Window is very compact: render cleanly at size 7 and smooth-scale to fit
    font = make_font(matched_path, 7)
    cw, ch = font.size("@")
    return font, max(1, cw), max(1, int(ch * LINE_SPACING)), True


def prerender_glyphs(font: pygame.font.Font):
    """Pre-render crisp bold pure-white ASCII symbols (exact reel look)."""
    glyphs = []
    for ch in ASCII_CHARS:
        if ch == " ":
            glyphs.append(None)
        else:
            glyphs.append(font.render(ch, True, TEXT_COLOR))
    return glyphs


def build_intro_particles(first_frame: np.ndarray, offset_x: int, offset_y: int,
                          cell_w: int, cell_h: int, canvas_w: int, canvas_h: int):
    """Create scattered start positions for every non-space symbol in frame 0."""
    rows, cols = first_frame.shape
    particles = []
    for r in range(rows):
        ty = offset_y + r * cell_h
        row_data = first_frame[r]
        for c in range(cols):
            idx = int(row_data[c])
            if idx == 0:
                continue
            tx = offset_x + c * cell_w
            sx = random.uniform(-canvas_w * 0.05, canvas_w * 1.05)
            sy = random.uniform(-canvas_h * 0.05, canvas_h * 1.05)
            delay = random.uniform(0.0, 0.28)
            particles.append((sx, sy, tx, ty, idx, delay))
    return particles


def render_ascii_frame(surface: pygame.Surface, frame_indices: np.ndarray,
                       glyphs: list, offset_x: int, offset_y: int,
                       cell_w: int, cell_h: int):
    """Blit an entire ASCII frame onto the target surface."""
    surface.fill(BG_COLOR)
    rows, cols = frame_indices.shape
    blits = []
    for r in range(rows):
        y = offset_y + r * cell_h
        row_data = frame_indices[r]
        for c in range(cols):
            glyph = glyphs[row_data[c]]
            if glyph is not None:
                blits.append((glyph, (offset_x + c * cell_w, y)))
    surface.blits(blits)


def blit_scaled_centered(dest: pygame.Surface, src: pygame.Surface):
    """Scale src preserving aspect ratio and center on dest with zero cropping."""
    dw, dh = dest.get_size()
    sw, sh = src.get_size()
    scale = min(dw / max(1, sw), dh / max(1, sh))
    nw, nh = max(1, int(sw * scale)), max(1, int(sh * scale))
    scaled = pygame.transform.smoothscale(src, (nw, nh))
    dest.fill(BG_COLOR)
    dest.blit(scaled, ((dw - nw) // 2, (dh - nh) // 2))


def try_start_music(music_path: str):
    """Play optional background audio if assets/music.mp3 exists."""
    if not os.path.exists(music_path):
        return
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.play(-1)
    except Exception as exc:
        print(f"Note: Could not play music ({exc})")


def main():
    if not os.path.exists(VIDEO_PATH):
        print(f"'{VIDEO_PATH}' not found — generating a built-in blinking eyes demo video...")
        generate_demo_video(VIDEO_PATH)

    pygame.init()
    info = pygame.display.Info()
    monitor_w, monitor_h = info.current_w, info.current_h
    matched_font_path = find_monospace_font()

    # Load ASCII frames once using canonical monospace cell aspect ratio
    base_font = make_font(matched_font_path, 10)
    base_cw, base_ch = base_font.size("@")
    base_rh = max(1, int(base_ch * LINE_SPACING))

    print("Loading and processing video frames...")
    ascii_frames, rows, source_fps = load_video_frames(VIDEO_PATH, COLS, max(1, base_cw), base_rh)
    fps = source_fps if source_fps else TARGET_FPS

    # Default half-screen window dimensions (16:9)
    win_w = max(640, int(monitor_w * WINDOW_SCALE))
    win_h = max(360, int(win_w * 9 / 16))
    if win_h > monitor_h - 100:
        win_h = monitor_h - 100
        win_w = int(win_h * 16 / 9)

    is_fullscreen = FULLSCREEN
    if is_fullscreen:
        screen_w, screen_h = monitor_w, monitor_h
        screen = pygame.display.set_mode((screen_w, screen_h), pygame.FULLSCREEN | pygame.DOUBLEBUF)
    else:
        screen_w, screen_h = win_w, win_h
        screen = pygame.display.set_mode((screen_w, screen_h), pygame.RESIZABLE | pygame.DOUBLEBUF)

    pygame.display.set_caption("ASCII Blinking Eyes")

    def rebuild_for_window(w: int, h: int):
        font, cw, rh, needs_scale = fit_layout(matched_font_path, w, h, COLS, rows)
        glyphs = prerender_glyphs(font)
        gw, gh = COLS * cw, rows * rh
        if needs_scale:
            off_surf = pygame.Surface((gw, gh))
            ox, oy = 0, 0
            cw_box, ch_box = gw, gh
        else:
            off_surf = None
            ox = (w - gw) // 2
            oy = (h - gh) // 2
            cw_box, ch_box = w, h
        return font, cw, rh, glyphs, off_surf, ox, oy, cw_box, ch_box

    font, cell_w, cell_h, glyphs, offscreen, offset_x, offset_y, box_w, box_h = rebuild_for_window(
        screen_w, screen_h
    )

    particles = build_intro_particles(
        ascii_frames[0], offset_x, offset_y, cell_w, cell_h, box_w, box_h
    )
    in_intro = ENABLE_INTRO
    intro_elapsed = 0.0

    try_start_music(MUSIC_PATH)

    clock = pygame.time.Clock()
    frame_idx = 0
    frame_accum = 0.0
    frame_duration = 1.0 / fps
    paused = False
    running = True

    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    in_intro = True
                    intro_elapsed = 0.0
                    frame_idx = 0
                    particles = build_intro_particles(
                        ascii_frames[0], offset_x, offset_y, cell_w, cell_h, box_w, box_h
                    )
                elif event.key == pygame.K_f:
                    is_fullscreen = not is_fullscreen
                    if is_fullscreen:
                        screen_w, screen_h = monitor_w, monitor_h
                        screen = pygame.display.set_mode(
                            (screen_w, screen_h), pygame.FULLSCREEN | pygame.DOUBLEBUF
                        )
                    else:
                        screen_w, screen_h = win_w, win_h
                        screen = pygame.display.set_mode(
                            (screen_w, screen_h), pygame.RESIZABLE | pygame.DOUBLEBUF
                        )
                    font, cell_w, cell_h, glyphs, offscreen, offset_x, offset_y, box_w, box_h = (
                        rebuild_for_window(screen_w, screen_h)
                    )
                    if in_intro:
                        particles = build_intro_particles(
                            ascii_frames[0], offset_x, offset_y, cell_w, cell_h, box_w, box_h
                        )
            elif event.type == pygame.VIDEORESIZE and not is_fullscreen:
                screen_w, screen_h = max(320, event.w), max(180, event.h)
                win_w, win_h = screen_w, screen_h
                screen = pygame.display.set_mode((screen_w, screen_h), pygame.RESIZABLE | pygame.DOUBLEBUF)
                font, cell_w, cell_h, glyphs, offscreen, offset_x, offset_y, box_w, box_h = (
                    rebuild_for_window(screen_w, screen_h)
                )
                if in_intro:
                    particles = build_intro_particles(
                        ascii_frames[0], offset_x, offset_y, cell_w, cell_h, box_w, box_h
                    )

        target_surf = offscreen if offscreen is not None else screen

        if in_intro:
            if not paused:
                intro_elapsed += dt
            target_surf.fill(BG_COLOR)
            blits = []
            for sx, sy, tx, ty, idx, delay in particles:
                local_t = (intro_elapsed - delay) / max(0.01, INTRO_DURATION - delay)
                local_t = max(0.0, min(1.0, local_t))
                eased = ease_out_cubic(local_t)
                x = sx + (tx - sx) * eased
                y = sy + (ty - sy) * eased
                blits.append((glyphs[idx], (int(x), int(y))))
            target_surf.blits(blits)

            if intro_elapsed >= INTRO_DURATION + INTRO_HOLD:
                in_intro = False
                frame_idx = 0
                frame_accum = 0.0
        else:
            if not paused:
                frame_accum += dt
                while frame_accum >= frame_duration:
                    frame_accum -= frame_duration
                    frame_idx = (frame_idx + 1) % len(ascii_frames)

            render_ascii_frame(
                target_surf, ascii_frames[frame_idx], glyphs, offset_x, offset_y, cell_w, cell_h
            )

        if offscreen is not None:
            blit_scaled_centered(screen, offscreen)

        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
