"""Verify axis coverage, bilingual shaping, extrema and interpolated outlines."""

from io import BytesIO
from statistics import median
from itertools import product
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.varLib.instancer import instantiateVariableFont
from variable import STREAM_POINTS, STREAM_TIP, AXES, ALTS, SPARSE, b
import pathops
import ornaments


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
        gs = vf.getGlyphSet(location=dict(wght=w, DRIP=40, SPLT=60))
        for name in names:
            pen = BoundsPen(gs)
            gs[name].draw(pen)
            yield name, pen.bounds[3]

    regular = dict(tops(400))
    cmap = vf.getBestCmap()
    # Exclude lamed and final forms when measuring the Hebrew body.
    body = [regular[cmap[ord(c)]] for c in "אבגדהוזחטיכמנסעפצקרשת"]
    assert abs(median(body) - 690) <= 0.5, median(body)
    for w in (250, 325, 375, 450, 550, 625, 700):
        for n, y in tops(w):
            assert abs(y - regular[n]) <= 0.5, (w, n, y, regular[n])
    print(len(names), "stable capital and Hebrew tops")


def check_symbols(vf, font):
    cmap = vf.getBestCmap()

    def axes(name):
        return {tag for delta in vf["gvar"].variations[name] for tag in delta.axes}

    for c in ornaments.LIQUID:
        n = cmap[ord(c)]
        assert axes(n) == {"wght", "DRIP"}, n
        assert axes(n + ".drop") == {"wght", "DRIP", "SPLT"}, n
        for d in [0, 25, 50, 75, 100]:
            loc = dict(SPLT=d)
            assert shape(font, c, loc) == [n + ".drop" if d else n], (c, d)
            assert shape(font, c, loc, False) == [n]
        assert shape(font, c * 3, dict(SPLT=60)) == [n + ".drop", n, n + ".drop"]
    for c in ornaments.CLEAN_DROPS + chr(b.IRON):
        n = cmap[ord(c)]
        assert axes(n) == (set() if ord(c) == b.IRON else {"wght"})
        assert shape(font, c, dict(SPLT=100)) == [n]


def check_symbol_spacing(vf, font):
    cmap = vf.getBestCmap()
    for c in "□■△▲←→" + ornaments.IRON_DRIP:
        name = cmap[ord(c)]
        code = vf["glyf"][name].program.getBytecode()
        assert code and code == vf["glyf"][name + ".drop"].program.getBytecode()
    for c in ornaments.LIQUID:
        name = cmap[ord(c)]
        assert vf["hmtx"][name][0] == vf["hmtx"][name + ".drop"][0]
    for d in (0, 100):
        font.set_variations({"SPLT": d})
        for text, rtl in [("L♥", False), ("△T", False), ("ג♡", True), ("♥ג", True)]:
            buf = hb.Buffer()
            buf.add_str(text)
            buf.guess_segment_properties()
            hb.shape(font, buf)
            i = int(rtl)
            pos = buf.glyph_positions[i]
            nominal = font.get_glyph_h_advance(buf.glyph_infos[i].codepoint)
            assert pos.x_advance < nominal, (text, d)
            assert pos.x_offset == (pos.x_advance - nominal if rtl else 0)


def check():
    reference = TTFont(b.OUT / "TipTipa-Regular.otf")
    for path in (b.OUT / "TipTipa-VF.ttf", b.OUT / "docs/TipTipa-VF.woff2"):
        vf = TTFont(path)
        additions = ornaments.STANDARD + ornaments.ORIGINALS
        cmap = vf.getBestCmap()
        assert set(cmap) == set(reference.getBestCmap()) | set(map(ord, additions))
        assert len(set(cmap.values())) == len(cmap)
        assert [
            (a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in vf["fvar"].axes
        ] == [a[:4] for a in AXES]
        check_heights(vf)
        vf.flavor = None
        buf = BytesIO()
        vf.save(buf)
        font = hb.Font(hb.Face(buf.getvalue()))
        check_symbols(vf, font)
        check_symbol_spacing(vf, font)
        for text in ["CRAZY", "טיפה משוגע"]:
            for d in [0, 60, 100]:
                loc = dict(SPLT=d)
                names = shape(font, text, loc)
                assert any(n.endswith(".drop") for n in names) == bool(d)
                assert not any(
                    n.endswith(".drop") for n in shape(font, text, loc, False)
                )
        old = hb.Font(hb.Face((b.OUT / "TipTipa-Wild.otf").read_bytes()))
        for text in ["Crazy Drops", "טיפה משוגע", "CRAZY", "0123456789"]:
            assert shape(font, text, {"SPLT": 25}) == shape(old, text, {})
        for text in ["Crazy Drops", "טיפה משוגע"]:
            amounts = [
                sum(n.endswith(".drop") for n in shape(font, text, {"SPLT": d}))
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
        inst = instantiateVariableFont(vf, dict(wght=w, DRIP=a, SPLT=d))
        glyf = inst["glyf"]
        gs = inst.getGlyphSet()

        def union(n):
            p = pathops.Path()
            gs[n].draw(p.getPen())
            p.simplify(clockwise=True)
            return p

        def count(n):
            return sum(c.clockwise for c in union(n).contours)

        # Physical symbols should remain a single piece after outline union.
        for c in additions:
            name = cmap[ord(c)]
            outline = union(name)
            streams = ornaments.STREAMS.get(c, ())
            assert sum(part.clockwise for part in outline.contours) == 1, (
                w,
                a,
                d,
                name,
            )
            # Each attached stream merges into the body without creating a hole.
            assert len(outline) == glyf[name].numberOfContours - len(streams), (
                w,
                a,
                d,
                name,
            )
            if c in ornaments.LIQUID:
                assert count(name + ".drop") == 1 + int(d > 0) + int(d > 76), (
                    name,
                    w,
                    a,
                    d,
                )
        if d == 100:
            # Both paint flecks fly out above the pool, one on each side.
            splat = cmap[ord(ornaments.SPLAT)]
            parts = sorted(union(splat + ".drop").contours, key=lambda p: abs(p.area))
            assert len(parts) == 3
            left, right = sorted(parts[:2], key=lambda p: p.bounds[0])
            mid = gs[splat].width / 2
            assert left.bounds[2] < mid < right.bounds[0]
            assert min(left.bounds[1], right.bounds[1]) > 400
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
                streams = 2 if c in "efilא" else 3
                if c in "ef":
                    # A bridge across either opening creates a new counter.
                    assert len(union(n)) == (2 if c == "e" else 1), (n, w, a)
                idx = body.endPtsOfContours[-1 - streams] + 1
                # Every mirrored pair along a stream must share the tip axis.
                for i in range(streams):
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
                    for i in range(streams)
                ]
                visible = 1 + int(a > 50) if c in "ef" else min(streams, 1 + a // 50)
                assert sum(length > 55 for length in lengths) == visible, (
                    n,
                    lengths,
                )
    print(len(locations), "locations passed")


if __name__ == "__main__":
    check()
