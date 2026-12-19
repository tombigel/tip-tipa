"""Vector specimen drawn from HarfBuzz output, including RTL positioning."""

from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
import uharfbuzz as hb
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as PDFTrueType
from build import IRON
from ornaments import STANDARD, ORIGINALS
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parent.parent
import shutil
import specimen_web as web
from functools import lru_cache

face = hb.Face((root / "TipTipa-VF.ttf").read_bytes())
tt = TTFont(root / "TipTipa-VF.ttf")
cm = tt.getBestCmap()
chars = {name: chr(cp) for cp, name in cm.items()}
tags = ("WILD", "DROP", "wght")
presets = {
    tt["name"].getDebugName(i.subfamilyNameID): tuple(
        int(i.coordinates[t]) for t in tags
    )
    for i in tt["fvar"].instances
}
site = "https://tiptipa.tombigel.com/"


@lru_cache(None)
def fonts(axes):
    location = dict(zip(tags, axes))
    font = hb.Font(face)
    font.set_variations(location)
    return font, tt.getGlyphSet(location=location)


# Embed ReportLab's bundled label font so viewers use the same advances.
pdfmetrics.registerFont(PDFTrueType("VeraBold", "VeraBd.ttf"))
W, H = 650, 930
c = Canvas(str(root / "Tip-Tipa-Specimen.pdf"), pagesize=(W, H), pageCompression=1)
c.setTitle("Tip Tipa Variable · טיפ טיפה · 2.006")
c.setAuthor("Tom Bigelajzen")
ink = "#241733"
cream = "#FFF6E3"
lime = "#D9F55D"
pink = "#FF98AC"
blue = "#97E4EA"
colors = [lime, blue, pink]


class Pen(BasePen):
    def _moveTo(self, p):
        self.p.moveTo(*p)

    def _lineTo(self, p):
        self.p.lineTo(*p)

    def _curveToOne(self, a, b, d):
        self.p.curveTo(*a, *b, *d)

    def _closePath(self):
        self.p.close()


def fill(color):
    c.setFillColor(HexColor(color))


def text(x, y, s, color=ink, size=11, right=False):
    fill(color)
    web.label(x, y, s, color, size, right)
    c.setFont("VeraBold", size * 0.94)
    (c.drawRightString if right else c.drawString)(x, H - y, s)


def rule(y, color):
    c.setStrokeColor(HexColor(color))
    web.line(34, y, W - 34, color, 0.65)
    c.setLineWidth(0.65)
    c.line(34, H - y, W - 34, H - y)


def start(i, bg, fg, heading):
    web.start(i, bg)
    fill(bg)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.bookmarkPage(str(i))
    c.addOutlineEntry(heading, str(i))
    text(34, 33, "TIP TIPA VARIABLE     /     " + heading.upper(), fg)
    text(W - 34, 33, "0%d    /    08" % i, fg, right=True)
    rule(48, fg)
    rule(884, fg)
    text(34, 907, "Tom Bigelajzen    /    tiptipa.tombigel.com", fg)
    web.link(888, 918)
    c.linkURL(site, (34, 12, 272, 42), relative=0)
    text(W - 34, 907, "SIL Open Font License 1.1", fg, right=True)


def show(
    s, x, y, sz, color=ink, width=582, axes=(40, 60, 400), on=True, align=0, names=None
):
    font, gs = fonts(axes)
    if names:
        run = [(n, gs[n].width, 0, 0) for n in names]
    else:
        b = hb.Buffer()
        b.add_str(s)
        b.guess_segment_properties()
        hb.shape(font, b, {"calt": on})
        run = [
            (tt.getGlyphName(i.codepoint), p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(b.glyph_infos, b.glyph_positions)
        ]
    total = sum(v[1] for v in run)
    scale = min(sz / 1000, width / max(total, 1))
    label = chars[names[0].removesuffix(".drop")] if names else s
    web.sample(
        label,
        x + align * (width - total * scale),
        y,
        scale,
        color,
        axes,
        on and not names,
        gs,
        names,
        total,
    )
    c.saveState()
    fill(color)
    c.translate(x + align * (width - total * scale), H - y)
    c.scale(scale, scale)
    for name, advance, dx, dy in run:
        assert name != ".notdef", s
        c.saveState()
        c.translate(dx, dy)
        pen = Pen(gs)
        pen.p = c.beginPath()
        gs[name].draw(pen)
        c.drawPath(pen.p, fill=1, stroke=0, fillMode=1)
        c.restoreState()
        c.translate(advance, 0)
    c.restoreState()


def link(y1, y2, axes):
    web.link(y1, y2, axes)
    c.linkURL(
        site
        + "?"
        + "&".join(f"{a}={v}" for a, v in zip(("wild", "drop", "weight"), axes)),
        (34, H - y2, 616, H - y1),
        relative=0,
    )


def track(x, y, width, fraction, color, base):
    web.track(x, y, width, fraction, color, base)
    c.setLineWidth(2.5)
    c.setStrokeColor(HexColor(base))
    c.line(x, H - y, x + width, H - y)
    c.setStrokeColor(HexColor(color))
    c.line(x, H - y, x + width * fraction, H - y)
    fill(color)
    c.circle(x + width * fraction, H - y, 4.6, stroke=0, fill=1)


ENGLISH = "Just a drop of hot wax revived my black quartz dragon."
HEBREW = "טיפה זלגה, ומתוך כתם צבע לח קפץ דרקון סגול ונשף אש."
assert set("abcdefghijklmnopqrstuvwxyz") <= set(ENGLISH.lower())
assert set(map(chr, range(0x05D0, 0x05EB))) <= set(HEBREW)


def pair(y, axes, color):
    show(ENGLISH, 34, y + 58, 26, color, 582, axes)
    show(HEBREW, 34, y + 99, 26, color, 582, axes, align=1)


start(1, ink, cream, "2.006    /    Design preview")
show("Tip Tipa", 30, 177, 122, lime, 590, presets["Wild"], align=0.5)
show("טיפ טיפה", 30, 344, 117, blue, 590, presets["Splash"], align=0.5)
text(34, 441, "ONE VARIABLE FONT     /     LATIN + HEBREW", cream, 13)
text(616, 441, "TTF    +    WOFF2", cream, 11, True)
text(
    34,
    463,
    "Tip Tipa was fully AI-generated under the creative direction of designer Tom Bigelajzen.",
    blue,
    12,
)
for i, (title, axes) in enumerate(
    [("Gentle", (0, 0, 400)), ("Regular", (40, 60, 400)), ("Splash", (100, 100, 400))]
):
    y = 475 + 135 * i
    rule(y, cream)
    text(34, y + 25, title.upper(), colors[i])
    text(
        616,
        y + 25,
        "Wildness %d     /     Drops %d     /     Weight %d" % axes,
        cream,
        10,
        True,
    )
    pair(y, axes, colors[i])
    link(y, y + 130, axes)
c.showPage()

for i, (title, values, base, caption) in enumerate(
    [
        (
            "Wildness",
            [0, 25, 50, 75, 100],
            (40, 0, 400),
            "Watch the attached drips grow from one to three on most core letters.",
        ),
        (
            "Drops",
            [0, 25, 50, 75, 100],
            (40, 60, 400),
            "Contextual alternates add scattered drops, pairs and occasional splashes.",
        ),
        (
            "Weight",
            [250, 363, 475, 588, 700],
            (100, 0, 400),
            "The strokes thicken and the hanging drops grow with them.",
        ),
    ]
):
    color = colors[i]
    start(2 + i, ink, cream, "Axis study    /    " + tags[i])
    show(title, 30, 131, 75, color, 410, base)
    text(
        616,
        104,
        "   /   ".join(
            f"{label} {v}"
            for j, (label, v) in enumerate(zip(["Wildness", "Drops", "Weight"], base))
            if i != j
        ),
        cream,
        11,
        True,
    )
    text(34, 197, caption, cream, 13)
    text(34, 220, "Select a row to try these settings in the live specimen.", cream, 11)
    for j, value in enumerate(values):
        y = 245 + 127 * j
        axes = list(base)
        axes[i] = value
        axes = tuple(axes)
        rule(y, "#675776")
        text(34, y + 26, f"{tags[i]}    {value}", color, 12)
        track(
            165,
            y + 22,
            445,
            (value - values[0]) / (values[-1] - values[0]),
            color,
            "#80718F",
        )
        pair(y, axes, color)
        link(y, y + 124, axes)
    c.showPage()

start(5, cream, ink, "Named instances")
text(34, 82, "Select a preset to edit it online.", ink, 13)
text(616, 82, "WILD      /      DROP      /      wght", ink, 11, True)
for i, name in enumerate(["Gentle", "Melt", "Regular", "Wild", "Splash", "Bold"]):
    axes = presets[name]
    y = 107 + i * 128
    rule(y, ink)
    text(34, y + 22, name.upper(), ink, 11)
    text(
        616,
        y + 22,
        "%d          /          %d          /          %d" % axes,
        ink,
        11,
        True,
    )
    pair(y, axes, ink)
    link(y, y + 125, axes)
c.showPage()


def grid(names, y, cols, step, sz, axes, color):
    cell = 582 / cols
    for i, n in enumerate(names):
        show(
            "",
            34 + i % cols * cell,
            y + i // cols * step,
            sz,
            color,
            cell - 2,
            axes,
            align=0.5,
            names=[n],
        )


latin = [
    k
    for k in sorted(cm)
    if (192 <= k < 384 and k not in (215, 247)) or k in (536, 537, 538, 539)
]
hebrew = list(range(1488, 1515))
symbols = list(map(ord, STANDARD + chr(IRON) + ORIGINALS))
others = sorted(set(cm) - set(latin) - set(hebrew) - set(symbols))
assert len(latin) + len(hebrew) + len(others) + len(symbols) == 408
start(6, cream, ink, "Character set    /    Regular")
text(34, 82, "HEBREW    /    INCLUDING FINAL FORMS", ink)
show("אבגדהוזחטיךכלםמןנסעףפץצקרשת", 34, 130, 32, ink, 582, on=False, align=0.5)
rule(164, ink)
text(34, 190, "BASIC LATIN, FIGURES AND SYMBOLS", ink)
grid([cm[k] for k in others], 226, 15, 43, 28, presets["Regular"], ink)
text(34, 646, "The two blank cells represent space and nonbreaking space.", ink, 10)
rule(665, ink)
text(34, 690, "SYMBOLS    /    STANDARD + PRIVATE USE", ink)
grid([cm[k] for k in symbols], 735, 13, 49, 32, presets["Regular"], ink)
text(34, 864, "35 symbols use all three axes. The two water drops vary in weight only. The thin iron stays fixed.", ink, 10)
c.showPage()

start(7, cream, ink, "Extended Latin    /    Regular")
show("Café  Ångström  Žluťoučký", 34, 114, 52, ink, 582, on=False, align=0.5)
rule(162, ink)
text(34, 189, "LATIN-1    /    LATIN EXTENDED-A    /    ROMANIAN COMMA FORMS", ink, 10)
grid([cm[k] for k in latin], 235, 15, 49, 27, presets["Regular"], ink)
c.showPage()

start(8, ink, cream, "Contextual alternates")
show("Drops", 30, 139, 82, blue, 397, presets["Splash"])
text(616, 106, "124 ALTERNATES", cream, 12, True)
text(
    34,
    216,
    "With calt enabled, even a single symbol can shed drops.",
    cream,
    13,
)
text(34, 239, "Set Drops to zero to keep only the attached drips.", cream, 13)
rule(263, cream)
alts = [cm[k] + ".drop" for k in sorted(cm) if cm[k] + ".drop" in tt.getGlyphOrder()]
assert len(alts) == 124
grid(alts, 313, 14, 58, 31, presets["Splash"], blue)
rule(823, cream)
text(34, 856, "Try the three sliders at tiptipa.tombigel.com", lime, 15)
link(829, 875, presets["Splash"])
c.showPage()
c.save()
shutil.copyfile(root / "Tip-Tipa-Specimen.pdf", root / "docs/Tip-Tipa-Specimen.pdf")

web.save()
