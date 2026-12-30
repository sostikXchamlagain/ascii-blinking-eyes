# ASCII Blinking Eyes

A monochrome ASCII art animation built with Python, Pygame, and OpenCV.

The application converts a blinking-eyes video into animated ASCII characters using the symbol ramp ` .:-=+*#%@`. It also features a particle animation that assembles the ASCII image on screen.

## Features

- Real-time-style ASCII video playback.
- Monochrome character rendering.
- Brightness and contrast normalization.
- Animated particle intro effect.
- Fullscreen and windowed display modes.
- Custom video support.
- Optional background music.

## Project Structure

```text
ascii-blinking-eyes/
├── assets/
│   ├── eyes.mp4
│   └── music.mp3
├── config.py
├── ascii_processor.py
├── generate_demo_eyes.py
├── main.py
├── requirements.txt
└── README.md
```

## Installation

### Prerequisites

Before installing, make sure you have:

- Python 3.9 or newer
- Git
- pip

### Clone the Repository

```bash
git clone https://github.com/sostikXchamlagain/ascii-blinking-eyes.git
cd ascii-blinking-eyes
```

### Create a Virtual Environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

###  Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run the Application

```bash
python main.py
```

## Controls

| Key | Action |
|---|---|
| ESC / Q | Quit |
| F | Toggle fullscreen |
| SPACE | Pause / Resume |
| R | Replay particle intro |

## Using Your Own Video

1. Choose a suitable close-up video of blinking eyes.
2. Rename the video to `eyes.mp4`.
3. Place it inside the `assets/` directory.
4. Run the application again.

To add background music, place an MP3 file named `music.mp3` inside the same `assets/` directory.

## Technologies Used

- **Python** — Main programming language.
- **Pygame** — Window management and animation rendering.
- **OpenCV** — Video processing.
- **NumPy** — Image and numerical processing.

Enjoy