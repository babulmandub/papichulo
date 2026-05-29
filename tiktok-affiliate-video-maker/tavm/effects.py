"""Pembuat string filter zoompan (efek Ken Burns) untuk ffmpeg.

Memakai variabel `on` (nomor frame output) sehingga gerakan deterministik
dan halus, tidak bergantung pada akumulasi `zoom`.
"""

from __future__ import annotations

ZOOM_AMOUNT = 0.15   # total zoom (15%)
PAN_ZOOM = 1.08      # zoom konstan saat melakukan pan


def zoompan_filter(effect: str, frames: int, fps: int, width: int,
                   height: int) -> str:
    """Bangun string filter zoompan untuk satu scene.

    `frames` adalah jumlah frame output untuk scene tersebut.
    """
    n = max(1, frames)
    s = f"{width}x{height}"
    cx = "iw/2-(iw/zoom/2)"
    cy = "ih/2-(ih/zoom/2)"

    if effect == "zoom_in":
        z = f"1.0+{ZOOM_AMOUNT}*on/{n}"
        x, y = cx, cy
    elif effect == "zoom_out":
        z = f"{1.0 + ZOOM_AMOUNT:.3f}-{ZOOM_AMOUNT}*on/{n}"
        x, y = cx, cy
    elif effect == "pan_left":
        z = f"{PAN_ZOOM}"
        x = f"(iw-iw/zoom)*(1-on/{n})"
        y = cy
    elif effect == "pan_right":
        z = f"{PAN_ZOOM}"
        x = f"(iw-iw/zoom)*(on/{n})"
        y = cy
    else:  # none / fallback -> diam di tengah
        z = "1.0"
        x, y = cx, cy

    return (
        f"zoompan=z='{z}':d=1:x='{x}':y='{y}':s={s}:fps={fps}"
    )
