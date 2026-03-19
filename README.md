# Foo Movie Creator

Create animated slideshow videos from a folder of photos. Every photo gets a random cinematic motion effect (zoom, pan, Ken Burns, etc.) — nothing is ever static.

## Requirements

- Python 3.8+
- [FFmpeg](https://ffmpeg.org/download.html) — must be installed and available on your `PATH`

## Installation

### Linux

```bash
# 1. Install FFmpeg
sudo apt update && sudo apt install ffmpeg  # Debian / Ubuntu
sudo dnf install ffmpeg                     # Fedora
sudo pacman -S ffmpeg                       # Arch

# 2. Clone or download the project and cd into root

# 3. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 4. Install Python dependencies
pip install -r requirements.txt
```

### Windows

```powershell
# 1. Install FFmpeg
#    Download from https://ffmpeg.org/download.html
#    Extract and add the bin\ folder to your system PATH
#    Verify: ffmpeg -version

# 2. Clone or download the project and cd into root

# 3. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate

# 4. Install Python dependencies
pip install -r requirements.txt
```

## Usage

```bash
python movie.py --help  # For help message
python movie.py <photos_dir> [options]
```

### Minimal example

```bash
python movie.py ./photos -o slideshow.mp4
```

### Full example

```bash
python movie.py ./photos \
    -o slideshow.mp4 \
    --duration 60 \
    --resolution 1920x1080 \
    --fps 30 \
    --count 15 \
    --min-photo-dur 2.5 \
    --max-photo-dur 6 \
    --effects zoom_in pan_right ken_burns slide_left \
    --seed 42
```

## Options

Use the `--help` flag to see all available options.

## Supported Image Formats

`.jpg` · `.jpeg` · `.png` · `.bmp` · `.tiff` · `.tif` · `.webp`

## Everyday Workflow

```bash
# Activate the environment (do this each session)

# Linux
source venv/bin/activate

# Windows
venv\Scripts\activate

# Run
python movie.py ./photos -o slideshow.mp4

# Deactivate when done
deactivate
```
