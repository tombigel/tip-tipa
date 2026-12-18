"""Render the title from Tip Tipa outlines with a rounded liquid surface.
Requires hb-view, NumPy, SciPy and Pillow. Run with python src/title.py.
"""

from pathlib import Path
from io import BytesIO
import subprocess
import numpy as np
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as blur
from PIL import Image

root = Path(__file__).resolve().parent.parent
for lang, name in [("en", "Tip Tipa"), ("he", "טיפ טיפה")]:
    raw = subprocess.check_output(
        [
            "hb-view",
            root / "TipTipa-Wild.otf",
            "--text=" + name,
            "--features=kern=1,calt=1",
            "--font-size=400",
            "--background=none",
            "--output-format=png",
        ]
    )
    alpha = Image.open(BytesIO(raw)).convert("RGBA").getchannel("A")
    mask = alpha.crop(alpha.getbbox())
    mask.thumbnail((1830, 550), Image.Resampling.LANCZOS)
    tile = Image.new("L", (1900, 700))
    tile.paste(mask, (int(950 - mask.width / 2), 55))
    inside = np.asarray(tile) > 127
    y, x = np.indices(inside.shape, dtype="f")
    # Fine suspended beads under selected drip tips.
    for lo, hi, r, gap in [(0, 650, 13, 26), (1180, 1720, 20, 36)]:
        yy, xx = np.where(inside[:, lo:hi])
        xp = lo + xx[yy >= yy.max() - 1].mean()
        yp = yy.max() + gap + r
        inside |= ((x - xp) / r) ** 2 + ((y - yp) / (r * 1.26)) ** 2 < 1
    # Inflate the outlines and let the suspended beads round out independently.
    d = blur(edt(inside) - edt(~inside), 5) + 4
    t = np.clip(d / 48, 0, 1)
    h = 48 * np.sqrt(t * (2 - t))
    height = blur(h, 5) * 0.63 + blur(h, 14) * 0.51
    height += 1.4 * np.sin(x / 36 + y / 56) + 1.1 * np.cos(y / 29 - x / 57)
    gy, gx = np.gradient(height)
    nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
    nx, ny = -gx * nz, -gy * nz

    def tint(rgb, v):
        return v[..., None] * np.array(rgb)

    # Warm key from upper left and cool green light through the thin edges.
    light = np.clip(0.60 * nz - 0.44 * nx - 0.71 * ny, 0, 1)
    f = np.clip(0.09 + 0.86 * light + 0.06 * np.cos(y / 86), 0, 1)
    rgb = tint([21, 70, 3], 1 - f) + tint([193, 252, 8], f)
    rgb += tint([11, 34, 0], nz)
    rgb += tint([68, 86, 2], np.exp(-(((d - 6) / 6) ** 2)) * np.maximum(ny, 0))

    # A wide softbox, a small hard reflection, and a narrow bounce below.
    soft = np.exp(-(((ny + 0.46) / 0.33) ** 2) - ((nx + 0.28) / 0.49) ** 2)
    gloss = np.exp(-(((ny + 0.53) / 0.115) ** 2) - ((nx + 0.33) / 0.31) ** 2)
    bead = np.exp(-(((ny + 0.28) / 0.075) ** 2) - ((nx + 0.61) / 0.105) ** 2)
    bounce = np.exp(-(((ny - 0.72) / 0.09) ** 2) - ((nx - 0.38) / 0.31) ** 2)
    rgb += tint([48, 48, 19], soft) + tint([176, 150, 232], gloss + bead)
    rgb += tint([94, 130, 40], bounce)

    # The deeper, offset underside catches a little reflected green.
    under = np.roll(d, (11, 6), axis=(0, 1))
    face = np.clip(d + 0.5, 0, 1)
    rgb = rgb * face[..., None] + tint(
        [36, 89, 2], (1 - face) * (0.73 + 0.23 * np.cos(d * 0.24))
    )
    rgba = np.dstack((rgb, 255 * np.clip(np.maximum(d, under) + 0.5, 0, 1)))
    result = Image.fromarray(np.uint8(np.clip(rgba, 0, 255)))
    result.resize((950, 350), Image.Resampling.LANCZOS).save(
        root / "docs" / f"title-{lang}.webp", quality=96
    )
