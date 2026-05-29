"""Pemuatan & validasi konfigurasi video (file JSON)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Optional

VALID_EFFECTS = {"zoom_in", "zoom_out", "pan_left", "pan_right", "none"}


class ConfigError(Exception):
    """Error konfigurasi yang ramah-pengguna."""


@dataclass
class VoiceConfig:
    enabled: bool = True
    lang: str = "id"
    tld: str = "com"
    slow: bool = False

    @staticmethod
    def from_dict(d: dict) -> "VoiceConfig":
        d = d or {}
        return VoiceConfig(
            enabled=bool(d.get("enabled", True)),
            lang=str(d.get("lang", "id")),
            tld=str(d.get("tld", "com")),
            slow=bool(d.get("slow", False)),
        )


@dataclass
class MusicConfig:
    enabled: bool = False
    file: Optional[str] = None
    volume: float = 0.12

    @staticmethod
    def from_dict(d: dict) -> "MusicConfig":
        d = d or {}
        return MusicConfig(
            enabled=bool(d.get("enabled", False)),
            file=d.get("file"),
            volume=float(d.get("volume", 0.12)),
        )


@dataclass
class BrandConfig:
    primary_color: str = "#FE2C55"   # warna khas TikTok (merah-pink)
    accent_color: str = "#25F4EE"    # cyan
    text_color: str = "#FFFFFF"
    font: Optional[str] = None       # path font kustom (opsional)

    @staticmethod
    def from_dict(d: dict) -> "BrandConfig":
        d = d or {}
        return BrandConfig(
            primary_color=str(d.get("primary_color", "#FE2C55")),
            accent_color=str(d.get("accent_color", "#25F4EE")),
            text_color=str(d.get("text_color", "#FFFFFF")),
            font=d.get("font"),
        )


@dataclass
class Scene:
    image: Optional[str] = None
    headline: str = ""
    subtext: str = ""
    badge: str = ""              # mis. "DISKON 50%" atau harga
    voiceover: str = ""
    duration: Optional[float] = None  # detik; jika None dihitung dari voiceover
    effect: str = "zoom_in"

    @staticmethod
    def from_dict(d: dict, idx: int) -> "Scene":
        if not isinstance(d, dict):
            raise ConfigError(f"Scene #{idx + 1} harus berupa object/dict.")
        effect = str(d.get("effect", "zoom_in"))
        if effect not in VALID_EFFECTS:
            raise ConfigError(
                f"Scene #{idx + 1}: effect '{effect}' tidak valid. "
                f"Pilihan: {', '.join(sorted(VALID_EFFECTS))}."
            )
        dur = d.get("duration")
        if dur is not None:
            try:
                dur = float(dur)
            except (TypeError, ValueError):
                raise ConfigError(f"Scene #{idx + 1}: duration harus angka.")
            if dur <= 0:
                raise ConfigError(f"Scene #{idx + 1}: duration harus > 0.")
        return Scene(
            image=d.get("image"),
            headline=str(d.get("headline", "")),
            subtext=str(d.get("subtext", "")),
            badge=str(d.get("badge", "")),
            voiceover=str(d.get("voiceover", "")),
            duration=dur,
            effect=effect,
        )


@dataclass
class VideoConfig:
    product_name: str = "Produk"
    width: int = 1080
    height: int = 1920
    fps: int = 30
    min_scene_duration: float = 2.5
    voice_padding: float = 0.6   # jeda hening setelah voiceover (detik)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    music: MusicConfig = field(default_factory=MusicConfig)
    brand: BrandConfig = field(default_factory=BrandConfig)
    scenes: list[Scene] = field(default_factory=list)
    base_dir: str = "."

    @staticmethod
    def from_dict(d: dict, base_dir: str) -> "VideoConfig":
        if not isinstance(d, dict):
            raise ConfigError("Konfigurasi harus berupa object JSON.")
        res = d.get("resolution", [1080, 1920])
        try:
            width, height = int(res[0]), int(res[1])
        except (TypeError, ValueError, IndexError):
            raise ConfigError("resolution harus berupa [lebar, tinggi].")

        scenes_raw = d.get("scenes", [])
        if not isinstance(scenes_raw, list) or not scenes_raw:
            raise ConfigError("Minimal harus ada 1 scene di field 'scenes'.")
        scenes = [Scene.from_dict(s, i) for i, s in enumerate(scenes_raw)]

        # CTA opsional -> jadikan scene tambahan di akhir
        cta = d.get("cta")
        if cta:
            scenes.append(
                Scene(
                    image=cta.get("image"),
                    headline=str(cta.get("text", "Yuk cek keranjang kuning!")),
                    subtext=str(cta.get("subtext", "")),
                    badge=str(cta.get("badge", "")),
                    voiceover=str(cta.get("voiceover", "")),
                    duration=cta.get("duration"),
                    effect=str(cta.get("effect", "zoom_out")),
                )
            )

        return VideoConfig(
            product_name=str(d.get("product_name", "Produk")),
            width=width,
            height=height,
            fps=int(d.get("fps", 30)),
            min_scene_duration=float(d.get("min_scene_duration", 2.5)),
            voice_padding=float(d.get("voice_padding", 0.6)),
            voice=VoiceConfig.from_dict(d.get("voice", {})),
            music=MusicConfig.from_dict(d.get("music", {})),
            brand=BrandConfig.from_dict(d.get("brand", {})),
            scenes=scenes,
            base_dir=base_dir,
        )

    def resolve(self, path: Optional[str]) -> Optional[str]:
        """Selesaikan path relatif terhadap folder file config."""
        if not path:
            return None
        if os.path.isabs(path):
            return path
        return os.path.normpath(os.path.join(self.base_dir, path))


def load_config(path: str) -> VideoConfig:
    if not os.path.isfile(path):
        raise ConfigError(f"File config tidak ditemukan: {path}")
    with open(path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigError(f"JSON tidak valid di {path}: {e}")
    base_dir = os.path.dirname(os.path.abspath(path))
    cfg = VideoConfig.from_dict(data, base_dir)

    # Validasi keberadaan file gambar
    for i, sc in enumerate(cfg.scenes):
        if sc.image:
            full = cfg.resolve(sc.image)
            if not os.path.isfile(full):
                raise ConfigError(
                    f"Scene #{i + 1}: gambar tidak ditemukan: {full}"
                )
    if cfg.music.enabled and cfg.music.file:
        mfull = cfg.resolve(cfg.music.file)
        if not os.path.isfile(mfull):
            raise ConfigError(f"File musik tidak ditemukan: {mfull}")
    return cfg
