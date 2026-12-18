"""Verify axis coverage, bilingual shaping, extrema and interpolated outlines."""

from io import BytesIO
from itertools import product
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from variable import AXES, ALTS, b
import pathops


def shape(font, text, location, calt=True):
    font.set_variations(location)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"calt": calt})
    return [font.get_glyph_name(g.codepoint) for g in buf.glyph_infos]


def check():
    reference = TTFont(b.OUT / "TipTipa-Regular.otf")
    for path in (b.OUT / "TipTipa-VF.ttf", b.OUT / "docs/TipTipa-VF.woff2"):
        vf = TTFont(path)
        assert set(vf.getBestCmap()) == set(reference.getBestCmap())
        assert [
            (a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in vf["fvar"].axes
        ] == [a[:4] for a in AXES]
        vf.flavor = None
        buf = BytesIO()
        vf.save(buf)
        font = hb.Font(hb.Face(buf.getvalue()))
        for text in ["CRAZY", "טיפה משוגע"]:
            for d in [0, 60, 100]:
                loc = dict(DROP=d)
                names = shape(font, text, loc)
                assert any(n.endswith(".drop") for n in names) == bool(d)
                assert not any(
                    n.endswith(".drop") for n in shape(font, text, loc, False)
                )
        print(path, "coverage and shaping passed")
    for w, a, d in list(product([250, 400, 700], [0, 23, 40, 100], [0, 100])) + [
        (325, 12, 35),
        (250, 100, 78),
        (250, 100, 85),
        (700, 0, 95),
        (565, 71, 80),
        (400, 40, 60),
    ]:
        inst = instantiateVariableFont(vf, dict(wght=w, WILD=a, DROP=d))
        glyf = inst["glyf"]
        gs = inst.getGlyphSet()

        def count(n):
            p = pathops.Path()
            gs[n].draw(p.getPen())
            p.simplify(clockwise=True)
            return sum(c.clockwise for c in p.contours)

        for name in inst.getGlyphOrder():
            g = glyf[name]
            if g.numberOfContours:
                assert -730 <= g.yMin < g.yMax <= 1150, (w, a, d, name)
        for c in ALTS:
            n = inst.getBestCmap()[ord(c)]
            assert count(n + ".drop") == count(n) + bool(d) + (d > 78), (w, a, d, n)
            if d <= 78:
                assert len(set(glyf[n + ".drop"].coordinates[-8:])) == 1
            if d == 0:
                assert len(set(glyf[n + ".drop"].coordinates[-16:-8])) == 1
    print("30 locations passed")


if __name__ == "__main__":
    check()
