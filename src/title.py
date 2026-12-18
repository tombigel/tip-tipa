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
            "--features=calt=1",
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
    d = blur(edt(inside) - edt(~inside), 2.4)
    # Round off the meniscus near the silhouette, then shade its surface normals.
    t = np.maximum(0, d)
    height = np.sqrt(np.maximum(0, 43**2 - np.maximum(0, 43 - t) ** 2)) + t * 0.11
    height = (
        blur(height, 3)
        + 0.65 * np.sin(x / 32 + y / 51)
        + 0.55 * np.cos(y / 21 - x / 41)
    )
    gy, gx = np.gradient(height)
    nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
    nx, ny = -gx * nz, -gy * nz
    light = np.clip(0.68 * nz - 0.27 * nx - 0.65 * ny, 0, 1)
    rim = (1 - nz) ** 2
    fresnel = np.exp(-(((d - 5) / 3) ** 2))
    f = np.clip(0.27 + 0.69 * light + 0.09 * np.sin(y / 70) + 0.22 * rim, 0, 1)

    # Luminous core, darker liquid edges and two reflected studio strip lights.
    def tint(rgb, v):
        return v[..., None] * np.array(rgb)

    rgb = tint([18, 83, 1], 1 - f) + tint([201, 255, 6], f**1.45)
    rgb += tint([14, 55, 0], nz) + tint([152, 214, 5], fresnel)
    shine = np.exp(-(((ny + 0.62) / 0.12) ** 2) - ((nx + 0.26) / 0.48) ** 2)
    shine += 0.8 * np.exp(-(((ny - 0.73) / 0.115) ** 2) - ((nx - 0.24) / 0.44) ** 2)
    shine += 0.65 * np.exp(-(((nx + 0.86) / 0.072) ** 2) - ((ny + 0.12) / 0.42) ** 2)
    rgb += tint([174, 172, 242], shine) + tint([22, 40, 7], rim)
    rgba = np.dstack((rgb, 255 * np.clip(d + 0.5, 0, 1)))
    result = Image.fromarray(np.uint8(np.clip(rgba, 0, 255)))
    result.resize((950, 350), Image.Resampling.LANCZOS).save(
        root / "docs" / f"title-{lang}.webp", quality=96
    )
