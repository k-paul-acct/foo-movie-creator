#!/usr/bin/env python3

import argparse
import random
import sys
from pathlib import Path

import numpy as np
from moviepy import VideoClip, concatenate_videoclips
from PIL import Image

# Supported image extensions
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp"}

# All available effects
ALL_EFFECTS = [
    "zoom_in",
    "zoom_out",
    "slide_left",
    "slide_right",
    "slide_up",
    "slide_down",
    "pan_left",
    "pan_right",
    "pan_up",
    "pan_down",
    "zoom_in_pan_right",
    "zoom_in_pan_left",
    "zoom_out_pan_right",
    "zoom_out_pan_left",
    "rotate_zoom",
    "ken_burns",
]


# Helpers


def load_and_fit(
    image_path: str, out_w: int, out_h: int, padding: float = 0.15
) -> np.ndarray:
    """
    Load an image and scale it to fill (out_w, out_h) with extra `padding`
    margin on all sides so that motion effects never reveal black borders.
    """
    target_w = int(out_w * (1 + padding * 2))
    target_h = int(out_h * (1 + padding * 2))

    img = Image.open(image_path).convert("RGB")
    iw, ih = img.size

    # Scale to cover the padded canvas
    scale = max(target_w / iw, target_h / ih)
    new_w = int(iw * scale)
    new_h = int(ih * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)

    # Centre-crop to padded canvas
    x0 = (new_w - target_w) // 2
    y0 = (new_h - target_h) // 2
    img = img.crop((x0, y0, x0 + target_w, y0 + target_h))

    return np.array(img)


def ease_inout(t: float) -> float:
    """Smooth cubic ease-in-out: 0 → 1."""
    return t * t * (3 - 2 * t)


# Effect factory


def make_effect_clip(
    image_path: str,
    effect: str,
    duration: float,
    out_w: int,
    out_h: int,
    fps: int,
) -> VideoClip:
    """
    Return a MoviePy clip for *image_path* with the requested animated *effect*.
    Every frame is generated dynamically — no static photo is ever shown.
    """
    canvas = load_and_fit(image_path, out_w, out_h)
    c_h, c_w = canvas.shape[:2]  # padded canvas dimensions

    # How far (normalised) the view centre can travel without hitting an edge
    pad_x = (c_w - out_w) / 2
    pad_y = (c_h - out_h) / 2
    mx = pad_x / c_w
    my = pad_y / c_h

    cx0, cy0 = 0.5, 0.5  # normalised centre of padded canvas

    def crop(cx: float, cy: float, zoom: float) -> "function":
        """Return the numpy frame for a given centre + zoom."""
        crop_w = int(out_w / zoom)
        crop_h = int(out_h / zoom)
        px = int(cx * c_w)
        py = int(cy * c_h)
        x0 = max(0, min(px - crop_w // 2, c_w - crop_w))
        y0 = max(0, min(py - crop_h // 2, c_h - crop_h))
        patch = canvas[y0 : y0 + crop_h, x0 : x0 + crop_w]
        return np.array(Image.fromarray(patch).resize((out_w, out_h), Image.BILINEAR))

    # Per-effect frame functions

    if effect == "zoom_in":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0, cy0, 1.0 + 0.35 * p)

    elif effect == "zoom_out":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0, cy0, 1.35 - 0.35 * p)

    elif effect == "slide_left":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 + mx * (1 - 2 * p), cy0, 1.0)

    elif effect == "slide_right":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 - mx * (1 - 2 * p), cy0, 1.0)

    elif effect == "slide_up":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0, cy0 + my * (1 - 2 * p), 1.0)

    elif effect == "slide_down":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0, cy0 - my * (1 - 2 * p), 1.0)

    elif effect == "pan_left":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 + mx - 2 * mx * p, cy0, 1.0)

    elif effect == "pan_right":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 - mx + 2 * mx * p, cy0, 1.0)

    elif effect == "pan_up":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0, cy0 + my - 2 * my * p, 1.0)

    elif effect == "pan_down":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0, cy0 - my + 2 * my * p, 1.0)

    elif effect == "zoom_in_pan_right":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 - mx + 2 * mx * p, cy0, 1.0 + 0.3 * p)

    elif effect == "zoom_in_pan_left":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 + mx - 2 * mx * p, cy0, 1.0 + 0.3 * p)

    elif effect == "zoom_out_pan_right":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 - mx + 2 * mx * p, cy0, 1.3 - 0.3 * p)

    elif effect == "zoom_out_pan_left":

        def frame(t):
            p = ease_inout(t / duration)
            return crop(cx0 + mx - 2 * mx * p, cy0, 1.3 - 0.3 * p)

    elif effect == "rotate_zoom":

        def frame(t):
            p = ease_inout(t / duration)
            z = 1.15 + 0.2 * np.sin(p * np.pi)
            patch_w = int(out_w / z)
            patch_h = int(out_h / z)
            x0 = (c_w - patch_w) // 2
            y0 = (c_h - patch_h) // 2
            patch = canvas[y0 : y0 + patch_h, x0 : x0 + patch_w]
            img = Image.fromarray(patch).resize((out_w, out_h), Image.BILINEAR)
            angle = 5 * np.sin(p * np.pi)
            img = img.rotate(angle, resample=Image.BILINEAR, expand=False)
            return np.array(img)

    elif effect == "ken_burns":
        # Seeded per-image so re-runs with same seed are reproducible
        rng = random.Random(hash(image_path))
        sx, sy = rng.uniform(0.46, 0.54), rng.uniform(0.46, 0.54)
        ex, ey = rng.uniform(0.46, 0.54), rng.uniform(0.46, 0.54)
        sz, ez = rng.uniform(1.05, 1.15), rng.uniform(1.2, 1.4)

        def frame(t):
            p = ease_inout(t / duration)
            return crop(
                sx + (ex - sx) * p,
                sy + (ey - sy) * p,
                sz + (ez - sz) * p,
            )

    else:
        raise ValueError(f"Unknown effect: {effect!r}")

    return VideoClip(frame, duration=duration).with_fps(fps)


# CLI


def parse_resolution(s: str):
    match s.lower():
        case "4k" | "uhd":
            s = "3840x2160"
        case "2k" | "qhd" | "wqhd":
            s = "2560x1440"
        case "fhd":
            s = "1920x1080"
        case "hd":
            s = "1280x720"
        case "sd":
            s = "640x480"
        case _:
            pass

    try:
        w, h = s.lower().split("x")
        return int(w), int(h)
    except Exception:
        raise argparse.ArgumentTypeError(
            f"Resolution must be WxH, e.g. 1920x1080 or common shorthand, e.g. FHD — got: {s!r}"
        )


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="movie",
        description="Create animated videos from photos with cinematic motion effects.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("photos_dir", help="Directory containing source photos.")
    p.add_argument(
        "-o",
        "--output",
        default="output.mp4",
        metavar="FILE",
        help="Output video file (default: output.mp4).",
    )
    p.add_argument(
        "--duration",
        type=float,
        default=None,
        metavar="SECONDS",
        help="Target total video duration in seconds. "
        "Scales per-photo durations proportionally.",
    )
    p.add_argument(
        "--fps",
        type=int,
        default=24,
        metavar="N",
        help="Frames per second (default: 24).",
    )
    p.add_argument(
        "--resolution",
        type=parse_resolution,
        default="1920x1080",
        metavar="WxH",
        help="Output resolution (default: 1920x1080). Supports common resolutions (SD, FHD, UHD, etc.).",
    )
    p.add_argument(
        "--count",
        type=int,
        default=None,
        metavar="N",
        help="Number of photos to pick randomly (default: all photos).",
    )
    p.add_argument(
        "--min-photo-dur",
        type=float,
        default=3.0,
        metavar="SECONDS",
        help="Minimum per-photo duration (default: 3.0).",
    )
    p.add_argument(
        "--max-photo-dur",
        type=float,
        default=7.0,
        metavar="SECONDS",
        help="Maximum per-photo duration (default: 7.0).",
    )
    p.add_argument(
        "--effects",
        nargs="+",
        choices=ALL_EFFECTS,
        default=ALL_EFFECTS,
        metavar="EFFECT",
        help=f"Effects pool to draw from (default: all). "
        f"Choices: {', '.join(ALL_EFFECTS)}",
    )
    p.add_argument(
        "--seed",
        type=int,
        default=None,
        metavar="N",
        help="Random seed for fully reproducible output.",
    )
    p.add_argument(
        "--codec",
        default="libx264",
        help="FFmpeg video codec (default: libx264).",
    )
    p.add_argument(
        "--quality",
        type=int,
        default=23,
        metavar="CRF",
        help="CRF quality for libx264/libx265 (lower = better, default: 23).",
    )
    return p


def main():
    parser = build_parser()
    args = parser.parse_args()

    # Validate inputs
    photos_dir = Path(args.photos_dir)
    if not photos_dir.is_dir():
        parser.error(f"Not a directory: {photos_dir}")

    all_photos = sorted(
        p for p in photos_dir.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
    )
    if not all_photos:
        parser.error(f"No supported images found in: {photos_dir}")

    if args.min_photo_dur <= 0 or args.max_photo_dur <= 0:
        parser.error("Photo durations must be positive.")
    if args.min_photo_dur > args.max_photo_dur:
        parser.error("--min-photo-dur must be ≤ --max-photo-dur.")
    if args.fps < 1:
        parser.error("--fps must be ≥ 1.")

    # Randomness
    rng = random.Random(args.seed)

    # Photo selection
    count = min(args.count or len(all_photos), len(all_photos))
    selected = rng.sample(all_photos, count)
    rng.shuffle(selected)

    # Assign random durations
    durations = [rng.uniform(args.min_photo_dur, args.max_photo_dur) for _ in selected]
    if args.duration is not None:
        scale = args.duration / sum(durations)
        durations = [d * scale for d in durations]

    # Assign random effects (no same effect twice in a row)
    effects = []
    last = None
    pool = args.effects
    for _ in selected:
        choices = [e for e in pool if e != last] or pool
        pick = rng.choice(choices)
        effects.append(pick)
        last = pick

    out_w, out_h = args.resolution

    # Summary
    print(f"\n🎬  Building video from {len(selected)} photos")
    print(f"    Resolution : {out_w}×{out_h}  |  FPS: {args.fps}")
    print(f"    Total dur  : {sum(durations):.1f}s")
    print(f"    Output     : {args.output}\n")

    # Build clips
    clips = []
    for i, (photo, dur, eff) in enumerate(zip(selected, durations, effects), 1):
        print(f"  [{i:>3}/{len(selected)}]  {photo.name:<40}  {dur:5.2f}s  → {eff}")
        try:
            clip = make_effect_clip(
                str(photo),
                effect=eff,
                duration=dur,
                out_w=out_w,
                out_h=out_h,
                fps=args.fps,
            )
            clips.append(clip)
        except Exception as exc:
            print(f"           ⚠  Skipped ({exc})")

    if not clips:
        print("\n❌  No clips were produced. Exiting.")
        sys.exit(1)

    # Concatenate & render
    print(f"\n⚙   Concatenating {len(clips)} clips …")
    final = concatenate_videoclips(clips, method="compose")

    print(f"💾  Writing → {args.output}")
    final.write_videofile(
        args.output,
        fps=args.fps,
        codec=args.codec,
        ffmpeg_params=["-crf", str(args.quality)],
        logger="bar",
    )

    print(f"\n✅  Done! Video saved to: {args.output}")


if __name__ == "__main__":
    main()
