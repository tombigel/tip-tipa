"""Check the shipped repertoire and contextual alternates with HarfBuzz."""

from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb
import string
import unicodedata
from fontTools.pens.recordingPen import RecordingPen

outlines = {}

root = Path(__file__).resolve().parent.parent
required = {*range(32, 127), *range(160, 384), *range(1488, 1515)}
for style in ("Regular", "Melt", "Wild"):
    path = root / f"TipTipa-{style}.otf"
    font = TTFont(path)
    face = hb.Font(hb.Face(path.read_bytes()))
    assert required <= font.getBestCmap().keys()
    assert font["name"].getDebugName(16) == "Tip Tipa"
    assert font["name"].getDebugName(17) == style
    drops = [n for n in font.getGlyphOrder() if n.endswith(".drop")]
    assert len(drops) == 33
    for name in drops:
        assert font["hmtx"][name][0] == font["hmtx"][name[:-5]][0]
    for sample in ("CRAZY", "טפטוף"):
        for enabled in (False, True):
            buf = hb.Buffer()
            buf.add_str(sample)
            buf.guess_segment_properties()
            hb.shape(face, buf, {"calt": enabled})
            names = [font.getGlyphName(i.codepoint) for i in buf.glyph_infos]
            assert ".notdef" not in names
            assert any(n.endswith(".drop") for n in names) == enabled, names

    # Verify glyph origins, not just the line width. For RTL pairs the
    # wrong offset can tighten the preceding pair instead.
    def origins(sample, kern, calt):
        buf = hb.Buffer()
        buf.add_str(sample)
        buf.guess_segment_properties()
        hb.shape(face, buf, {"kern": kern, "calt": calt})
        x = 0
        points = {}
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            points[info.cluster] = x + pos.x_offset
            x += pos.x_advance
        return points

    wild = style == "Wild"
    for sample, expected in [
        ("משוגע", [0, 0, -87 if wild else -94, -60 if wild else -70]),
        ("גוגל", [-18, -87 if wild else -94, -60 if wild else -70]),
        ("Crazy", [-16, -60 if wild else -76, 0, -29]),
    ]:
        for calt in (False, True):
            before = origins(sample, False, calt)
            after = origins(sample, True, calt)
            for i, delta in enumerate(expected):
                gap = abs(after[i + 1] - after[i]) - abs(before[i + 1] - before[i])
                assert gap == delta, (style, sample, i, gap, delta)
    print(style, len(font.getBestCmap()), "characters verified")
    glyphs = font.getGlyphSet()
    for codepoint, name in font.getBestCmap().items():
        ch = chr(codepoint)
        if ch in string.punctuation or unicodedata.category(ch) == "Sc":
            pen = RecordingPen()
            glyphs[name].draw(pen)
            assert pen.value
            outlines.setdefault(ch, []).append(tuple(pen.value))

assert set(string.punctuation + "¢£¤¥₪€") <= outlines.keys()
for ch, drawings in outlines.items():
    assert len(set(drawings)) == 3, ch
    assert (
        len({sum(op == "moveTo" for op, _ in drawing) for drawing in drawings}) == 1
    ), ch
print(len(outlines), "symbols with distinct outlines in all three styles")


def shape(face, text, calt):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf, {"calt": calt})
    return [
        (i.codepoint, p.x_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


for style in ("Regular", "Melt", "Wild"):
    original = root / f"TipTipa-{style}.otf"
    companion = root / f"TipTipaNoDrops-{style}.otf"
    original_font = TTFont(original)
    companion_font = TTFont(companion)
    assert "GSUB" not in companion_font
    assert not any(n.endswith(".drop") for n in companion_font.getGlyphOrder())
    assert companion_font.getBestCmap() == original_font.getBestCmap()
    assert companion_font["name"].getDebugName(16) == "Tip Tipa No Drops"
    assert companion_font["name"].getDebugName(6) == companion.stem
    for tag, attrs in [
        ("hhea", ("ascent", "descent", "lineGap")),
        ("OS/2", ("sTypoAscender", "sTypoDescender", "sTypoLineGap")),
    ]:
        for attr in attrs:
            assert getattr(companion_font[tag], attr) == getattr(
                original_font[tag], attr
            )
    for name in companion_font.getGlyphOrder():
        assert companion_font["hmtx"][name] == original_font["hmtx"][name]
        pens = [RecordingPen(), RecordingPen()]
        for font, pen in zip((original_font, companion_font), pens):
            font.getGlyphSet()[name].draw(pen)
        assert pens[0].value == pens[1].value, name
    plain = hb.Font(hb.Face(companion.read_bytes()))
    normal = hb.Font(hb.Face(original.read_bytes()))
    for sample in (
        "CRAZY",
        "Crazy Drops",
        "טיפה משוגע",
        "טפטוף",
        "גוגל",
        "AVATAR",
        "2024",
        "€42",
    ):
        assert (
            shape(plain, sample, True)
            == shape(plain, sample, False)
            == shape(normal, sample, False)
        )
    print(style, "No Drops matches the original with calt off")
