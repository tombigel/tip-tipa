"""Verify axis coverage, bilingual shaping, extrema and interpolated outlines."""

from io import BytesIO
from itertools import product
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.varLib.instancer import instantiateVariableFont
from variable import STREAM_POINTS, STREAM_TIP, AXES, ALTS, SPARSE, b
import pathops


def shape(font, text, location, calt=True):
    font.set_variations(location)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"calt": calt})
    return [font.get_glyph_name(g.codepoint) for g in buf.glyph_infos]


def check_heights(vf):
    # Compare visible Bezier extrema, not control boxes or OS/2 metadata.
    names = [
        name
        for cp, name in vf.getBestCmap().items()
        if chr(cp).isupper() or 1488 <= cp <= 1514
    ]
    names += [name + ".drop" for name in names if name + ".drop" in vf["glyf"]]

    def tops(w):
        gs = vf.getGlyphSet(location=dict(wght=w, WILD=40, DROP=60))
        for name in names:
            pen = BoundsPen(gs)
            gs[name].draw(pen)
            yield name, pen.bounds[3]

    regular = dict(tops(400))
    for w in (250, 325, 375, 450, 550, 625, 700):
        for n, y in tops(w):
            assert abs(y - regular[n]) <= 0.5, (w, n, y, regular[n])
    print(len(names), "stable capital and Hebrew tops")


def check():
    reference = TTFont(b.OUT / "TipTipa-Regular.otf")
    for path in (b.OUT / "TipTipa-VF.ttf", b.OUT / "docs/TipTipa-VF.woff2"):
        vf = TTFont(path)
        assert set(vf.getBestCmap()) == set(reference.getBestCmap())
        assert [
            (a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in vf["fvar"].axes
        ] == [a[:4] for a in AXES]
        check_heights(vf)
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
        old = hb.Font(hb.Face((b.OUT / "TipTipa-Wild.otf").read_bytes()))
        for text in ["Crazy Drops", "טיפה משוגע", "CRAZY", "0123456789"]:
            assert shape(font, text, {"DROP": 25}) == shape(old, text, {})
        for text in ["Crazy Drops", "טיפה משוגע"]:
            amounts = [
                sum(n.endswith(".drop") for n in shape(font, text, {"DROP": d}))
                for d in (0, 25, 50, 75, 100)
            ]
            print(text, amounts)
            assert 0 == amounts[0] < amounts[1] < amounts[2] <= amounts[3] < amounts[4]
        print(path, "coverage and shaping passed")
    locations = list(product([250, 400, 700], [0, 50, 100], [0, 25, 50, 75, 100])) + [
        (400, 40, 60),
        (325, 25, 35),
        (565, 75, 92),
    ]
    for w, a, d in locations:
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
            expected = (
                int(d > 0)
                + int(d > (60 if c in SPARSE else 76))
                + int(c in "rRש7" and d > 85)
            )
            diff = count(n + ".drop") - count(n)
            assert diff == expected, (w, a, d, n, diff, expected)
            if d == 0:
                body = glyf[n]
                idx = body.endPtsOfContours[-4] + 1
                # Every mirrored pair along a stream must share the tip axis.
                for i in range(3):
                    start = idx + STREAM_POINTS * i
                    pts = body.coordinates[start : start + STREAM_POINTS]
                    axis = pts[STREAM_TIP][0]
                    for j in range(1, STREAM_TIP + 1):
                        left = pts[(STREAM_TIP + j) % STREAM_POINTS]
                        right = pts[STREAM_TIP - j]
                        assert (
                            abs(left[0] + right[0] - 2 * axis) <= 1
                            and left[1] == right[1]
                        ), (n, w, a, i, j)
                lengths = [
                    body.coordinates[idx + STREAM_POINTS * i][1]
                    - body.coordinates[idx + STREAM_POINTS * i + STREAM_TIP][1]
                    for i in range(3)
                ]
                assert sum(length > 55 for length in lengths) == 1 + a // 50, (
                    n,
                    lengths,
                )
    print(len(locations), "locations passed")


if __name__ == "__main__":
    check()
