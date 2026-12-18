"""Check the shipped repertoire and contextual alternates with HarfBuzz."""
from pathlib import Path
from fontTools.ttLib import TTFont
import uharfbuzz as hb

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
    print(style, len(font.getBestCmap()), "characters verified")
