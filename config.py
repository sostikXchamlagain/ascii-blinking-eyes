"""Configuration settings for the ASCII Blinking Eyes renderer."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Input media paths
VIDEO_PATH = os.path.join(BASE_DIR, "assets", "eyes.mp4")
MUSIC_PATH = os.path.join(BASE_DIR, "assets", "music.mp3")

# Exact dark-to-bright ASCII symbol ramp seen in the 26s video (00:22):
ASCII_CHARS = " .:-=+*#%@"

# Grid & typography settings (crisp bold dot-matrix look like 00:22)
COLS = 180                 # Horizontal ASCII resolution
FONT_NAME = "Consolas"     # Fallback monospace fonts handled automatically
FONT_SIZE = 10             # Auto-fitted to current window width & height
FONT_BOLD = True           # Bold glyphs give the glowing dot-matrix look from the reel
LINE_SPACING = 1.0         # Clean un-squashed row spacing

# Display & animation settings
FULLSCREEN = False         # Opens in half-screen windowed mode (ideal for recording over VS Code); press 'F' for fullscreen
WINDOW_SCALE = 0.62        # Default half-screen window size relative to monitor width (16:9)
TARGET_FPS = 30            # Playback FPS (matches source video if available)
BG_COLOR = (0, 0, 0)       # Pure black background
TEXT_COLOR = (255, 255, 255)  # Pure crisp white symbols (exact reel look)
GAMMA = 0.88               # Balanced eye/sclera brightness while keeping pupils, lashes & bindi deep black

# Particle scatter-to-face intro animation
ENABLE_INTRO = True
INTRO_DURATION = 2.4       # Seconds for scattered symbols to assemble into the face
INTRO_HOLD = 0.25          # Brief pause before video playback starts
