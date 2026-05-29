"""Generator aset & config contoh agar tool bisa langsung dicoba."""

from __future__ import annotations

import json
import os

from PIL import Image, ImageDraw

from .utils import find_font


def _placeholder(path: str, label: str, c1, c2) -> None:
    w, h = 1200, 1200
    # gradient vertikal (buat 1px lalu resize, jauh lebih cepat)
    strip = Image.new("RGB", (1, h))
    sp = strip.load()
    for y in range(h):
        ty = y / (h - 1)
        sp[0, y] = (
            int(c1[0] + (c2[0] - c1[0]) * ty),
            int(c1[1] + (c2[1] - c1[1]) * ty),
            int(c1[2] + (c2[2] - c1[2]) * ty),
        )
    img = strip.resize((w, h))
    d = ImageDraw.Draw(img)
    # bentuk produk dummy (kotak rounded di tengah)
    d.rounded_rectangle([w * 0.22, h * 0.24, w * 0.78, h * 0.76],
                        radius=60, fill=(255, 255, 255))
    font = find_font(None, bold=True)
    from PIL import ImageFont
    f = ImageFont.truetype(font, 90)
    tw = d.textlength(label, font=f)
    d.text(((w - tw) / 2, h * 0.46), label, font=f, fill=(40, 40, 40))
    img.save(path)


SAMPLE_CONFIG = {
    "product_name": "Smartwatch Pro X",
    "resolution": [1080, 1920],
    "fps": 30,
    "min_scene_duration": 2.5,
    "voice": {"enabled": True, "lang": "id"},
    "music": {"enabled": False, "file": "assets/music.mp3", "volume": 0.12},
    "brand": {
        "primary_color": "#FE2C55",
        "accent_color": "#25F4EE",
        "text_color": "#FFFFFF",
    },
    "scenes": [
        {
            "image": "assets/product1.jpg",
            "badge": "VIRAL",
            "headline": "Smartwatch ini lagi VIRAL di TikTok!",
            "subtext": "Baterai awet 7 hari, anti air",
            "voiceover": "Smartwatch ini lagi viral banget di TikTok. Baterainya awet sampai tujuh hari dan tahan air.",
            "effect": "zoom_in",
        },
        {
            "image": "assets/product2.jpg",
            "badge": "FITUR",
            "headline": "Bisa pantau detak jantung & tidur",
            "subtext": "Layar AMOLED super jernih",
            "voiceover": "Bisa pantau detak jantung, kualitas tidur, dan layarnya AMOLED yang super jernih.",
            "effect": "pan_left",
        },
        {
            "image": "assets/product3.jpg",
            "badge": "DISKON 50%",
            "headline": "Cuma 299 ribu hari ini aja!",
            "subtext": "Stok terbatas, buruan checkout",
            "voiceover": "Dan hari ini cuma dua ratus sembilan puluh sembilan ribu. Stok terbatas ya!",
            "effect": "zoom_in",
        },
    ],
    "cta": {
        "text": "Klik keranjang kuning sekarang!",
        "subtext": "Link ada di bio & keranjang kuning",
        "voiceover": "Yuk langsung checkout, klik keranjang kuning di bawah sekarang juga.",
        "effect": "zoom_out",
    },
}


def init_project(target_dir: str) -> str:
    """Buat config contoh + aset placeholder di target_dir."""
    assets = os.path.join(target_dir, "assets")
    os.makedirs(assets, exist_ok=True)
    _placeholder(os.path.join(assets, "product1.jpg"), "PRODUK 1",
                 (255, 94, 120), (120, 20, 60))
    _placeholder(os.path.join(assets, "product2.jpg"), "PRODUK 2",
                 (37, 244, 238), (10, 90, 110))
    _placeholder(os.path.join(assets, "product3.jpg"), "PRODUK 3",
                 (255, 200, 60), (140, 90, 10))

    cfg_path = os.path.join(target_dir, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(SAMPLE_CONFIG, f, ensure_ascii=False, indent=2)
    return cfg_path
