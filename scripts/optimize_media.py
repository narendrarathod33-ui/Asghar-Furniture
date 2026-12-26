#!/usr/bin/env python3
"""Optimize oversized existing media without changing its identity or aspect ratio.

Requires Pillow. Use --video for the muted homepage video/poster; ffmpeg may be
on PATH or supplied by the optional imageio-ffmpeg Python package.
"""

import argparse
import base64
import io
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parent.parent
IMAGE_ROOT = ROOT / "assets/img"


def optimize_webp(path, max_width):
    original = path.stat().st_size
    if original < 120_000:
        return (0, 0)
    with Image.open(path) as source:
        source.load()
        mode = "RGBA" if "A" in source.getbands() or "transparency" in source.info else "RGB"
        image = source.convert(mode)
        if image.width > max_width:
            image = image.resize((max_width, round(image.height * max_width / image.width)), Image.Resampling.LANCZOS)
        options = {"format": "WEBP", "quality": 78, "method": 6}
        if source.info.get("icc_profile"):
            options["icc_profile"] = source.info["icc_profile"]
        output = io.BytesIO()
        image.save(output, **options)
    data = output.getvalue()
    if len(data) >= original * .85:
        return (0, 0)
    path.write_bytes(data)
    return (original, len(data))


def optimize_tamara():
    path = IMAGE_ROOT / "pay/tamarasvg.svg"
    text = path.read_text(encoding="utf-8")
    match = re.search(r'data:image/png;base64,([^\s"\']+)', text)
    if not match:
        return (0, 0)
    original = path.stat().st_size
    data = base64.b64decode(match.group(1))
    with Image.open(io.BytesIO(data)) as source:
        source.load()
        image = source.convert("RGBA")
        if image.width > 372:
            image = image.resize((372, round(image.height * 372 / image.width)), Image.Resampling.LANCZOS)
        output = io.BytesIO()
        image.save(output, format="PNG", optimize=True)
    encoded = base64.b64encode(output.getvalue()).decode("ascii")
    new_text = text[:match.start(1)] + encoded + text[match.end(1):]
    if len(new_text.encode("utf-8")) >= original * .85:
        return (0, 0)
    path.write_text(new_text, encoding="utf-8")
    return (original, path.stat().st_size)


def ffmpeg_executable():
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return None


def optimize_video():
    executable = ffmpeg_executable()
    if not executable:
        return "ffmpeg not found; install ffmpeg or imageio-ffmpeg to optimize the video"
    path = IMAGE_ROOT / "slider/christmas-sale-tv.mp4"
    poster = IMAGE_ROOT / "slider/christmas-sale-poster.webp"
    original = path.stat().st_size
    with tempfile.TemporaryDirectory() as directory:
        directory = Path(directory)
        video = directory / "video.mp4"
        frame = directory / "poster.png"
        subprocess.run([executable, "-hide_banner", "-loglevel", "error", "-i", str(path), "-an", "-c:v", "libx264", "-crf", "27", "-preset", "slow", "-movflags", "+faststart", "-y", str(video)], check=True)
        if video.stat().st_size < original:
            path.write_bytes(video.read_bytes())
        subprocess.run([executable, "-hide_banner", "-loglevel", "error", "-ss", "1", "-i", str(path), "-frames:v", "1", "-vf", "scale=1200:-1", "-y", str(frame)], check=True)
        with Image.open(frame) as image:
            image.convert("RGB").save(poster, format="WEBP", quality=80, method=6)
    return f"video {original:,} -> {path.stat().st_size:,} bytes; poster {poster.stat().st_size:,} bytes"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", action="store_true", help="also optimize the homepage video and generate its poster")
    args = parser.parse_args()
    changed = []
    for directory, max_width in (("products", 1000), ("slider", 1905), ("banners", 1600), ("blog", 1200), ("pages2", 1200)):
        for path in sorted((IMAGE_ROOT / directory).glob("*.webp")):
            before, after = optimize_webp(path, max_width)
            if before:
                changed.append((str(path.relative_to(ROOT)), before, after))
    before, after = optimize_tamara()
    if before:
        changed.append(("assets/img/pay/tamarasvg.svg", before, after))
    for path, before, after in changed:
        print(f"{path}: {before:,} -> {after:,} bytes ({(before-after)/before:.0%} smaller)")
    print(f"{len(changed)} images optimized; {sum(x[1]-x[2] for x in changed):,} bytes saved")
    if args.video:
        print(optimize_video())


if __name__ == "__main__":
    main()
