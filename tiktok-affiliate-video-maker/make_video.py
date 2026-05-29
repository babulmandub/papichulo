#!/usr/bin/env python3
"""TikTok Affiliate Video Maker - CLI.

Contoh pemakaian:
    python make_video.py init my_project        # buat config + aset contoh
    python make_video.py render my_project/config.json -o hasil.mp4
    python make_video.py demo                    # buat video demo cepat
"""

from __future__ import annotations

import argparse
import os
import sys

from tavm import __version__
from tavm.config import ConfigError, load_config
from tavm.utils import FFmpegError, require_ffmpeg


def cmd_render(args: argparse.Namespace) -> int:
    require_ffmpeg()
    cfg = load_config(args.config)
    from tavm.video import build

    out = args.output or os.path.splitext(os.path.basename(args.config))[0] + ".mp4"
    build(cfg, out, keep_temp=args.keep_temp, verbose=not args.quiet)
    print(f"\nVideo siap: {os.path.abspath(out)}")
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    from tavm.sample import init_project

    target = args.dir
    os.makedirs(target, exist_ok=True)
    cfg_path = init_project(target)
    print(f"Project contoh dibuat di: {os.path.abspath(target)}")
    print(f"Edit config: {cfg_path}")
    print(f"Lalu render: python make_video.py render {cfg_path} -o hasil.mp4")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    require_ffmpeg()
    import tempfile

    from tavm.sample import init_project
    from tavm.video import build

    work = args.dir or tempfile.mkdtemp(prefix="tavm_demo_")
    os.makedirs(work, exist_ok=True)
    cfg_path = init_project(work)
    cfg = load_config(cfg_path)
    out = args.output or "demo.mp4"
    build(cfg, out, verbose=not args.quiet)
    print(f"\nVideo demo siap: {os.path.abspath(out)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="make_video",
        description="Otomasi pembuat video affiliate TikTok (9:16) - Python + ffmpeg.",
    )
    parser.add_argument("--version", action="version", version=f"tavm {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_render = sub.add_parser("render", help="Render video dari file config JSON.")
    p_render.add_argument("config", help="Path ke file config JSON.")
    p_render.add_argument("-o", "--output", help="Path output mp4.")
    p_render.add_argument("--keep-temp", action="store_true",
                          help="Simpan file sementara (debug).")
    p_render.add_argument("-q", "--quiet", action="store_true", help="Mode senyap.")
    p_render.set_defaults(func=cmd_render)

    p_init = sub.add_parser("init", help="Buat project contoh (config + aset).")
    p_init.add_argument("dir", nargs="?", default="my_project",
                        help="Folder tujuan (default: my_project).")
    p_init.set_defaults(func=cmd_init)

    p_demo = sub.add_parser("demo", help="Render video demo cepat (aset otomatis).")
    p_demo.add_argument("-o", "--output", help="Path output mp4 (default demo.mp4).")
    p_demo.add_argument("--dir", help="Folder kerja untuk aset demo.")
    p_demo.add_argument("-q", "--quiet", action="store_true", help="Mode senyap.")
    p_demo.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ConfigError, FFmpegError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDibatalkan.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
