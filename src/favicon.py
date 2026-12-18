"""Generate the site icons from the Wild capital T using fontTools and librsvg."""

from pathlib import Path
import subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image

root = Path(__file__).resolve().parent.parent
docs = root / "docs"
font = TTFont(root / "TipTipa-Wild.otf")
glyphs = font.getGlyphSet()
letter = glyphs[font.getBestCmap()[ord("T")]]
bounds = BoundsPen(glyphs)
letter.draw(bounds)
left, bottom, right, top = bounds.bounds
# Widen the crossbar optically so the side drips survive at 16 px.
sx, sy = 652 / (right - left), 826 / (top - bottom)
pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v, 1)))
letter.draw(TransformPen(pen, (sx, 0, 0, -sy, 186 - left * sx, 96 + top * sy)))
svg = docs / "favicon.svg"
svg.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">
  <linearGradient id="lime" x2="0" y2="1">
    <stop stop-color="#e0ff62"/>
    <stop offset=".52" stop-color="#bafa12"/>
    <stop offset="1" stop-color="#8de707"/>
  </linearGradient>
  <rect width="1024" height="1024" rx="230" fill="#241733"/>
  <path fill="url(#lime)" d="{pen.getCommands()}"/>
</svg>
""")
png = docs / "favicon.png"
subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", "-o", png, svg], check=True)
Image.open(png).save(
    docs / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)]
)
