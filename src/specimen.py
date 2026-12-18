"""Vector specimen drawn from HarfBuzz output, including RTL positioning."""

from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
import uharfbuzz as hb
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor

root = Path(__file__).resolve().parent.parent
fonts = {}
for style in ("Regular", "Melt", "Wild"):
    f = root / ("TipTipa-" + style + ".otf")
    fonts[style] = (hb.Font(hb.Face(f.read_bytes())), TTFont(f))
W, H = 650, 930
c = Canvas(str(root / "Tip-Tipa-Specimen.pdf"), pagesize=(W, H), pageCompression=1)
c.setTitle("Tip Tipa / טיפ טיפה     •     Type specimen")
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
    c.setFont("Helvetica-Bold", size)
    (c.drawRightString if right else c.drawString)(x, H - y, s)


def rule(y, color):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(0.65)
    c.line(34, H - y, W - 34, H - y)


def start(i, bg, fg, heading):
    fill(bg)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.bookmarkPage(str(i))
    c.addOutlineEntry(heading, str(i))
    text(34, 33, "TIP TIPA     /     " + heading.upper(), fg)
    text(W - 34, 33, "0%d    /    06" % i, fg, right=True)
    rule(48, fg)
    rule(884, fg)
    text(34, 907, "Tom Bigelajzen    /    tombigel.com", fg)
    text(W - 34, 907, "SIL Open Font License 1.1", fg, right=True)


def show(
    s, x, y, sz, color=ink, width=582, style="Regular", on=False, align=0, names=None
):
    font, tt = fonts[style]
    gs = tt.getGlyphSet()
    if names:
        run = [(n, tt["hmtx"][n][0], 0, 0) for n in names]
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


start(1, ink, cream, "Type specimen")
show("Tip Tipa", 30, 164, 120, lime, 590, align=0.5)
show("טיפ טיפה", 34, 319, 111, pink, 582, align=1)
for i, style in enumerate(fonts):
    y = 373 + i * 169
    rule(y, cream)
    text(34, y + 25, style.upper(), colors[i])
    text(616, y + 25, "Contextual alternates on", cream, 10, True)
    show("stay CRAZY", 31, y + 113, 97, colors[i], 587, style, True)
c.showPage()
for i, style in enumerate(fonts):
    start(2 + i, cream, ink, style)
    show(style, 31, 126, 77, ink, 367, style)
    show("טיפ טיפה", 408, 122, 44, ink, 210, style, align=1)
    fill(colors[i])
    c.roundRect(33, H - 242, 584, 78, 12, fill=1, stroke=0)
    show("Café  Ångström  Žluťoučký", 43, 213, 49, ink, 562, style, align=0.5)

    def row(chars, y, size=29, cols=17):
        for j, ch in enumerate(chars):
            show(
                ch, 34 + j * 582 / cols, y, size, ink, 582 / cols - 1, style, align=0.5
            )

    text(34, 268, "LATIN    /    BASIC AND EXTENDED", ink, 10)
    for n, s in enumerate(["ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"]):
        show(s, 34, 302 + n * 36, 31, ink, 582, style, align=0.5)
    latin = "".join(chr(q) for q in range(192, 384) if q not in (215, 247)) + "ȘșȚț"
    for j in range(0, len(latin), 20):
        row(latin[j : j + 20], 382 + j // 20 * 31.8, 20, 20)
    rule(690, ink)
    text(34, 709, "HEBREW    /    INCLUDING FINAL FORMS", ink, 10)
    show("אבגדהוזחטיךכלםמןנסעףפץצקרשת", 34, 743, 30, ink, 582, style, align=0.5)
    text(34, 783, "FIGURES AND SYMBOLS", ink, 10)
    show(
        "0123456789    $ ¢ £ ¤ ¥ ₪ €    ¼ ½ ¾    ± × ÷ =",
        34,
        816,
        28,
        ink,
        582,
        style,
        align=0.5,
    )
    show(
        "!? ¿¡  ( ) [ ] { }  @ # % & * +  /  : ;  “ ”  « »  © ®  ",
        34,
        858,
        23,
        ink,
        582,
        style,
        align=0.5,
    )
    c.showPage()
start(5, ink, cream, "Contextual alternates")
show("Drops", 30, 139, 87, pink)
text(34, 191, "OFF     /     Attached drips", cream, 12)
text(338, 191, "ON     /     Contextual drops", lime, 12)
for i, style in enumerate(fonts):
    y = 220 + i * 112
    rule(y, cream)
    text(34, y + 21, style.upper(), colors[i], 10)
    for j in range(2):
        show(
            "CRAZY",
            34 + 304 * j,
            y + 81,
            64,
            cream if not j else lime,
            270,
            style,
            bool(j),
        )
rule(562, cream)
text(34, 589, "MELT    /    ALL 33 ALTERNATE GLYPHS", blue)
names = [n for n in fonts["Melt"][1].getGlyphOrder() if n.endswith(".drop")]
for n, chars in enumerate(["CEHLMOPRSTW", "acehmnorsw", "0247", "תרשפמכטא"]):
    glyphs = [fonts["Melt"][1].getBestCmap()[ord(s)] + ".drop" for s in chars]
    show(
        "",
        [34, 34, 34, 290][n],
        [640, 699, 758, 758][n],
        43,
        cream,
        [582, 582, 244, 324][n],
        "Melt",
        names=glyphs,
    )
rule(789, cream)
for j in range(2):
    show(
        "טפטוף",
        34 + 304 * j,
        849,
        52,
        cream if not j else lime,
        270,
        "Wild",
        bool(j),
        align=1,
    )
c.showPage()
start(6, ink, cream, "Keyboard and currency")
rows = ["!?.,:;'\"`~^*|/\\", "()[]{}<>+-=_#%&@", "$¢£¤¥₪€"]
for i, style in enumerate(fonts):
    y = 80 + i * 273
    if i:
        rule(y - 28, cream)
    text(34, y, style.upper(), colors[i])
    for j, chars in enumerate(rows):
        cell = 582 / len(chars)
        for k, ch in enumerate(chars):
            show(
                ch,
                34 + k * cell,
                y + 55 + 72 * j,
                56 if j == 2 else 45,
                colors[i],
                cell - 2,
                style,
                align=0.5,
            )
c.showPage()
c.save()
