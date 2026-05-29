"""Pembuatan voiceover otomatis (Text-to-Speech) memakai gTTS."""

from __future__ import annotations

import os

from .config import VoiceConfig


class TTSError(Exception):
    pass


def synth(text: str, out_path: str, voice: VoiceConfig) -> str:
    """Buat file audio mp3 dari teks. Mengembalikan path output.

    Membutuhkan koneksi internet (gTTS memakai API Google Translate TTS).
    """
    text = (text or "").strip()
    if not text:
        raise TTSError("Teks voiceover kosong.")
    try:
        from gtts import gTTS
        from gtts.tts import gTTSError
    except ImportError as e:  # pragma: no cover
        raise TTSError(
            "Paket 'gTTS' belum terpasang. Jalankan: pip install gTTS"
        ) from e

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    try:
        tts = gTTS(text=text, lang=voice.lang, tld=voice.tld, slow=voice.slow)
        tts.save(out_path)
    except gTTSError as e:
        raise TTSError(
            f"Gagal membuat voiceover (cek koneksi internet / lang='{voice.lang}'): {e}"
        ) from e
    if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
        raise TTSError(f"File voiceover gagal dibuat: {out_path}")
    return out_path
