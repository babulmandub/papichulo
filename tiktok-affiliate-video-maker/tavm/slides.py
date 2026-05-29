"""Render gambar slide (background + overlay teks) memakai Pillow."""

from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import Scene, VideoConfig
from .utils import find_font, hex_to_rgb

SUPERSAMPLE = 2  # render background 2x agar efek zoom tetap tajam

# Area aman TikTok (perkiraan, dalam skala 1080x1920) agar teks tidak
# tertutup UI (caption, tombol like/share, dll).
TOP_SAFE = 150
BOTTOM_SAFE = 340
SIDE_SAFE = 70


def _load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont,
          max_width: int) -> list[str]:
    """Bungkus teks per kata agar muat dalam max_width."""
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        trial = f"{cur} {w}"
        if draw.textlength(trial, font=font) <= max_width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _text_block_height(lines: list[str], font: ImageFont.FreeTypeFont,
                       line_spacing: float) -> int:
    if not lines:
        return 0
    ascent, descent = font.getmetrics()
    line_h = int((ascent + descent) * line_spacing)
    return line_h * len(lines)


def _draw_centered_lines(draw: ImageDraw.ImageDraw, lines: list[str],
                         font: ImageFont.FreeTypeFont, cx: int, top: int,
                         fill, stroke_fill, stroke_w: int,
                         line_spacing: float) -> int:
    ascent, descent = font.getmetrics()
    line_h = int((ascent + descent) * line_spacing)
    y = top
    for ln in lines:
        w = draw.textlength(ln, font=font)
        draw.text(
            (cx - w / 2, y), ln, font=font, fill=fill,
            stroke_width=stroke_w, stroke_fill=stroke_fill,
        )
        y += line_h
    return y


def _gradient_bg(size: tuple[int, int], c1: tuple[int, int, int],
                 c2: tuple[int, int, int]) -> Image.Image:
    """Background gradient vertikal c1 -> c2."""
    w, h = size
    base = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        base.putpixel((0, y), (r, g, b))
    return base.resize((w, h))


def render_background(scene: Scene, cfg: VideoConfig, out_path: str) -> str:
    """Render background slide pada resolusi supersample, simpan PNG."""
    w = cfg.width * SUPERSAMPLE
    h = cfg.height * SUPERSAMPLE
    brand = cfg.brand

    img_path = cfg.resolve(scene.image)
    if img_path and os.path.isfile(img_path):
        src = Image.open(img_path).convert("RGB")
        canvas = _cover_blur_bg(src, (w, h))
        _paste_product(canvas, src, (w, h))
    else:
        c1 = hex_to_rgb(brand.primary_color)
        c2 = _darken(hex_to_rgb(brand.accent_color), 0.6)
        canvas = _gradient_bg((w, h), c1, c2)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    canvas.save(out_path)
    return out_path


def _cover_blur_bg(src: Image.Image, size: tuple[int, int]) -> Image.Image:
    w, h = size
    sw, sh = src.size
    scale = max(w / sw, h / sh)
    rw, rh = int(sw * scale), int(sh * scale)
    bg = src.resize((rw, rh)).crop(
        ((rw - w) // 2, (rh - h) // 2, (rw - w) // 2 + w, (rh - h) // 2 + h)
    )
    bg = bg.filter(ImageFilter.GaussianBlur(radius=max(8, w // 60)))
    # Gelapkan agar produk & teks menonjol
    overlay = Image.new("RGB", (w, h), (0, 0, 0))
    bg = Image.blend(bg, overlay, 0.45)
    return bg


def _paste_product(canvas: Image.Image, src: Image.Image,
                   size: tuple[int, int]) -> None:
    w, h = size
    max_w = int(w * 0.86)
    max_h = int(h * 0.58)
    sw, sh = src.size
    scale = min(max_w / sw, max_h / sh)
    pw, ph = max(1, int(sw * scale)), max(1, int(sh * scale))
    prod = src.resize((pw, ph))

    # Posisi: sedikit di atas tengah agar ada ruang teks di bawah
    px = (w - pw) // 2
    py = int(h * 0.30) - ph // 2
    py = max(int(h * 0.06), py)

    # Bayangan lembut di belakang produk
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    pad = int(w * 0.012)
    sd.rounded_rectangle(
        [px - pad, py - pad, px + pw + pad, py + ph + pad],
        radius=int(w * 0.03), fill=(0, 0, 0, 120),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=int(w * 0.02)))

    canvas_rgba = canvas.convert("RGBA")
    canvas_rgba.alpha_composite(shadow)
    canvas_rgba.paste(prod, (px, py))
    canvas.paste(canvas_rgba.convert("RGB"), (0, 0))


def _darken(c: tuple[int, int, int], f: float) -> tuple[int, int, int]:
    return (int(c[0] * f), int(c[1] * f), int(c[2] * f))


def render_overlay(scene: Scene, cfg: VideoConfig, out_path: str) -> str:
    """Render overlay teks transparan (RGBA) pada resolusi target."""
    w, h = cfg.width, cfg.height
    brand = cfg.brand
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_path = find_font(brand.font, bold=True)
    text_color = hex_to_rgb(brand.text_color) + (255,)
    stroke = (0, 0, 0, 230)

    # Scrim gradien gelap di bagian bawah untuk keterbacaan
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scrim)
    scrim_top = int(h * 0.52)
    for y in range(scrim_top, h):
        t = (y - scrim_top) / max(1, h - scrim_top)
        a = int(180 * (t ** 1.3))
        sd.line([(0, y), (w, y)], fill=(0, 0, 0, a))
    overlay.alpha_composite(scrim)

    cx = w // 2
    max_text_w = w - 2 * SIDE_SAFE

    # --- Badge / harga (pill di atas) ---
    if scene.badge.strip():
        bfont = _load_font(font_path, int(w * 0.052))
        bt = scene.badge.strip().upper()
        tw = draw.textlength(bt, font=bfont)
        asc, desc = bfont.getmetrics()
        th = asc + desc
        pad_x, pad_y = int(w * 0.04), int(h * 0.012)
        bw, bh = tw + 2 * pad_x, th + 2 * pad_y
        bx = cx - bw / 2
        by = TOP_SAFE
        draw.rounded_rectangle(
            [bx, by, bx + bw, by + bh], radius=int(bh / 2),
            fill=hex_to_rgb(brand.primary_color) + (255,),
        )
        draw.text((cx - tw / 2, by + pad_y), bt, font=bfont, fill=(255, 255, 255, 255))

    # --- Subtext (di bawah headline) ---
    subfont = _load_font(font_path, int(w * 0.045))
    sub_lines = _wrap(draw, scene.subtext.strip(), subfont, max_text_w) if scene.subtext.strip() else []
    sub_h = _text_block_height(sub_lines, subfont, 1.18)

    # --- Headline ---
    hfont = _load_font(font_path, int(w * 0.078))
    head_lines = _wrap(draw, scene.headline.strip(), hfont, max_text_w) if scene.headline.strip() else []
    head_h = _text_block_height(head_lines, hfont, 1.1)

    gap = int(h * 0.018)
    block_h = head_h + (gap + sub_h if sub_lines else 0)
    block_bottom = h - BOTTOM_SAFE
    block_top = block_bottom - block_h

    y = block_top
    if head_lines:
        y = _draw_centered_lines(
            draw, head_lines, hfont, cx, y, text_color, stroke,
            max(2, int(w * 0.006)), 1.1,
        )
    if sub_lines:
        y += gap
        _draw_centered_lines(
            draw, sub_lines, subfont, cx, y, text_color, stroke,
            max(2, int(w * 0.004)), 1.18,
        )

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    overlay.save(out_path)
    return out_path
