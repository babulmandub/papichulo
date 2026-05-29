"""Pipeline utama: rakit scene -> klip -> gabung -> mix musik (ffmpeg)."""

from __future__ import annotations

import os
import shutil
import tempfile

from . import slides, tts
from .config import Scene, VideoConfig
from .effects import zoompan_filter
from .utils import audio_duration, run


def _scene_duration(cfg: VideoConfig, scene: Scene, voice_path: str | None) -> float:
    if scene.duration is not None:
        return float(scene.duration)
    if voice_path:
        return max(cfg.min_scene_duration, audio_duration(voice_path) + cfg.voice_padding)
    return cfg.min_scene_duration


def _build_scene_clip(cfg: VideoConfig, scene: Scene, idx: int, work: str,
                      log) -> str:
    bg = os.path.join(work, f"bg_{idx}.png")
    ov = os.path.join(work, f"ov_{idx}.png")
    slides.render_background(scene, cfg, bg)
    slides.render_overlay(scene, cfg, ov)

    voice_path = None
    if cfg.voice.enabled and scene.voiceover.strip():
        voice_path = os.path.join(work, f"vo_{idx}.mp3")
        log(f"  - membuat voiceover scene #{idx + 1} ...")
        tts.synth(scene.voiceover, voice_path, cfg.voice)

    dur = _scene_duration(cfg, scene, voice_path)
    frames = max(1, round(dur * cfg.fps))
    zp = zoompan_filter(scene.effect, frames, cfg.fps, cfg.width, cfg.height)

    clip = os.path.join(work, f"clip_{idx}.mp4")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-loop", "1", "-framerate", str(cfg.fps), "-t", f"{dur:.3f}", "-i", bg,
        "-loop", "1", "-framerate", str(cfg.fps), "-t", f"{dur:.3f}", "-i", ov,
    ]
    if voice_path:
        cmd += ["-i", voice_path]
        audio_in = "[2:a]apad[a]"
    else:
        cmd += [
            "-f", "lavfi",
            "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        ]
        audio_in = "[2:a]apad[a]"

    fc = (
        f"[0:v]{zp}[bg];"
        f"[bg][1:v]overlay=0:0:format=auto[v];"
        f"{audio_in}"
    )
    cmd += [
        "-filter_complex", fc,
        "-map", "[v]", "-map", "[a]",
        "-t", f"{dur:.3f}",
        "-r", str(cfg.fps),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-video_track_timescale", "30000",
        clip,
    ]
    log(f"  - render klip scene #{idx + 1} (durasi {dur:.1f}s, efek {scene.effect}) ...")
    run(cmd)
    return clip


def _concat(clips: list[str], work: str, out: str) -> None:
    list_path = os.path.join(work, "concat.txt")
    with open(list_path, "w", encoding="utf-8") as f:
        for c in clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", list_path,
        "-c", "copy", out,
    ]
    run(cmd)


def _mix_music(cfg: VideoConfig, video_in: str, out: str) -> None:
    music = cfg.resolve(cfg.music.file)
    fc = (
        f"[1:a]volume={cfg.music.volume},aloop=loop=-1:size=2147483647[m];"
        f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=2[a]"
    )
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", video_in, "-i", music,
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", out,
    ]
    run(cmd)


def build(cfg: VideoConfig, out_path: str, work_dir: str | None = None,
          keep_temp: bool = False, verbose: bool = True) -> str:
    """Bangun video final. Mengembalikan path output."""
    def log(msg: str) -> None:
        if verbose:
            print(msg, flush=True)

    out_path = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    own_work = work_dir is None
    work = work_dir or tempfile.mkdtemp(prefix="tavm_")
    os.makedirs(work, exist_ok=True)

    try:
        clips: list[str] = []
        log(f"Membuat {len(cfg.scenes)} scene ...")
        for i, scene in enumerate(cfg.scenes):
            clips.append(_build_scene_clip(cfg, scene, i, work, log))

        concat_out = os.path.join(work, "concat.mp4")
        log("Menggabungkan semua scene ...")
        _concat(clips, work, concat_out)

        if cfg.music.enabled and cfg.music.file:
            log("Menambahkan background music ...")
            _mix_music(cfg, concat_out, out_path)
        else:
            shutil.copyfile(concat_out, out_path)

        log(f"Selesai: {out_path}")
        return out_path
    finally:
        if own_work and not keep_temp:
            shutil.rmtree(work, ignore_errors=True)
