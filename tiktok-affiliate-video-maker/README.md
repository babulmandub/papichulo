# TikTok Affiliate Video Maker (tavm)

Tool otomasi untuk membuat **video affiliate format TikTok (9:16, 1080×1920)**
dari gambar produk + teks + **voiceover otomatis (Bahasa Indonesia)**, dibuat
dengan **Python + ffmpeg**.

Cocok untuk affiliate/seller yang ingin produksi video promosi produk secara
cepat dan konsisten tanpa editing manual.

## Fitur

- Output vertikal **9:16** siap upload TikTok / Reels / Shorts
- **Voiceover otomatis** Bahasa Indonesia (gTTS) — durasi scene menyesuaikan suara
- **Teks overlay** otomatis: badge/harga, headline (hook), dan subtext
- Background **blur + gelap** otomatis di belakang produk agar produk menonjol
- Efek **Ken Burns** (zoom in/out, pan kiri/kanan) biar video tidak kaku
- **Background music** opsional (otomatis di-loop & volume dikecilkan)
- Konfigurasi lewat **satu file JSON** yang gampang dipakai ulang
- Area aman TikTok diperhitungkan supaya teks tidak tertutup UI

## Persyaratan

- Python 3.10+
- **ffmpeg** & **ffprobe** terpasang dan ada di PATH
  - Ubuntu/Debian: `sudo apt-get install -y ffmpeg`
  - macOS: `brew install ffmpeg`
  - Windows: unduh dari https://ffmpeg.org lalu tambahkan ke PATH
- Koneksi internet (gTTS memakai API Google untuk voiceover)

## Instalasi

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Cara Cepat (Quick Start)

1. Buat project contoh (config + gambar placeholder):

   ```bash
   python make_video.py init my_project
   ```

2. Render video dari config:

   ```bash
   python make_video.py render my_project/config.json -o hasil.mp4
   ```

3. Atau langsung buat video demo (aset dibuat otomatis):

   ```bash
   python make_video.py demo -o demo.mp4
   ```

Untuk video sungguhan: ganti file di `my_project/assets/` dengan foto produkmu,
lalu edit teks di `my_project/config.json` dan render ulang.

## Format Config (JSON)

```jsonc
{
  "product_name": "Smartwatch Pro X",
  "resolution": [1080, 1920],     // [lebar, tinggi]
  "fps": 30,
  "min_scene_duration": 2.5,       // durasi minimum tiap scene (detik)
  "voice_padding": 0.6,            // jeda hening setelah voiceover (detik)

  "voice": {                       // pengaturan voiceover
    "enabled": true,
    "lang": "id",                  // kode bahasa gTTS (id = Indonesia)
    "tld": "com",                  // aksen (mis. co.id)
    "slow": false
  },

  "music": {                       // background music (opsional)
    "enabled": false,
    "file": "assets/music.mp3",
    "volume": 0.12
  },

  "brand": {                       // warna & font
    "primary_color": "#FE2C55",    // warna badge/aksen
    "accent_color": "#25F4EE",
    "text_color": "#FFFFFF",
    "font": null                   // path file .ttf kustom (opsional)
  },

  "scenes": [
    {
      "image": "assets/product1.jpg",
      "badge": "VIRAL",            // pill kecil di atas (opsional)
      "headline": "Hook utama produk",
      "subtext": "Keterangan singkat",
      "voiceover": "Teks yang akan dibacakan suara.",
      "effect": "zoom_in",         // zoom_in | zoom_out | pan_left | pan_right | none
      "duration": null             // null = otomatis dari panjang voiceover
    }
  ],

  "cta": {                         // scene penutup (opsional)
    "text": "Klik keranjang kuning sekarang!",
    "subtext": "Link di bio & keranjang kuning",
    "voiceover": "Yuk langsung checkout sekarang.",
    "effect": "zoom_out"
  }
}
```

### Catatan field

- `image`: path relatif terhadap lokasi file config. Jika dikosongkan, scene
  memakai background gradien dari warna brand (berguna untuk CTA).
- `duration`: kalau diisi, durasi scene dipaksa ke nilai itu. Kalau `null` dan
  ada voiceover, durasi = panjang suara + `voice_padding` (minimal
  `min_scene_duration`).
- `effect`: efek gerakan kamera Ken Burns.

## Perintah CLI

```bash
python make_video.py init [folder]          # buat config + aset contoh
python make_video.py render <config.json> -o <output.mp4>
python make_video.py demo -o demo.mp4       # render demo cepat
python make_video.py --version
```

Opsi `render`:
- `-o, --output`  path output mp4
- `--keep-temp`   simpan file sementara (untuk debug)
- `-q, --quiet`   mode senyap

## Struktur Project

```
tiktok-affiliate-video-maker/
├── make_video.py        # CLI entrypoint
├── requirements.txt
├── tavm/
│   ├── config.py        # load & validasi config JSON
│   ├── tts.py           # voiceover (gTTS)
│   ├── slides.py        # render background + overlay teks (Pillow)
│   ├── effects.py       # filter Ken Burns (zoompan)
│   ├── video.py         # pipeline ffmpeg (klip -> gabung -> musik)
│   ├── sample.py        # generator config & aset contoh
│   └── utils.py         # helper ffmpeg/ffprobe/font/warna
└── README.md
```

## Tips Pemakaian

- Pakai foto produk resolusi tinggi (≥ 1080px) agar hasil tajam saat di-zoom.
- Buat `headline` pendek & nendang (maksimal ~6 kata) supaya mudah dibaca.
- Variasikan `effect` antar scene agar video terasa dinamis.
- Untuk aksen Indonesia yang berbeda, coba `"tld": "co.id"` pada `voice`.
- Tambahkan musik bebas-royalti lewat `music.file` agar lebih hidup.

## Disclaimer

Tool ini untuk membuat konten promosi produk yang sah. Pastikan klaim produk
(harga, diskon, fitur) yang kamu tulis benar dan sesuai ketentuan platform
TikTok serta program affiliate yang kamu ikuti.
