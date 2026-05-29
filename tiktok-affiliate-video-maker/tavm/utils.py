"""Utility umum: ffmpeg/ffprobe, font, warna."""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Optional


class FFmpegError(Exception):
    pass


def require_ffmpeg() -> None:
    """Pastikan ffmpeg & ffprobe tersedia di PATH."""
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise FFmpegError(
                f"'{tool}' tidak ditemukan. Install ffmpeg terlebih dahulu "
                "(mis. `sudo apt-get install -y ffmpeg`)."
            )


def run(cmd: list[str], quiet: bool = True) -> None:
    """Jalankan command, lempar error informatif jika gagal."""
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-15:])
        raise FFmpegError(
            f"Command gagal (exit {proc.returncode}):\n"
            f"  {' '.join(cmd)}\n--- stderr ---\n{tail}"
        )
    if not quiet and proc.stderr:
        print(proc.stderr)


def audio_duration(path: str) -> float:
    """Durasi audio (detik) via ffprobe."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", path,
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise FFmpegError(f"ffprobe gagal membaca durasi: {path}")
    try:
        data = json.loads(proc.stdout)
        return float(data["format"]["duration"])
    except (json.JSONDecodeError, KeyError, ValueError):
        raise FFmpegError(f"Tidak bisa parse durasi dari ffprobe: {path}")


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    """'#RRGGBB' -> (r, g, b)."""
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    if len(value) != 6:
        raise ValueError(f"Warna hex tidak valid: #{value}")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


# Kandidat font (dipakai jika user tidak memberi font kustom)
DEFAULT_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]

DEFAULT_FONT_REGULAR_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
    "/Library/Fonts/Arial.ttf",
    "C:/Windows/Fonts/arial.ttf",
]


def find_font(custom: Optional[str], bold: bool = True) -> str:
    import os

    if custom and os.path.isfile(custom):
        return custom
    candidates = DEFAULT_FONT_CANDIDATES if bold else DEFAULT_FONT_REGULAR_CANDIDATES
    for c in candidates:
        if os.path.isfile(c):
            return c
    raise FFmpegError(
        "Tidak menemukan font default. Set 'brand.font' di config ke path "
        "file .ttf yang valid."
    )
