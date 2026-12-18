"""Compress each complete OpenType font for web use and verify its tables."""

from pathlib import Path
from fontTools.ttLib import TTFont

root = Path(__file__).resolve().parent.parent
for source in sorted(root.glob("TipTipa*-*.otf")):
    target = source.with_suffix(".woff2")
    font = TTFont(source, recalcTimestamp=False)
    font.flavor = "woff2"
    font.save(target)
    original = TTFont(source)
    web = TTFont(target)
    assert original.keys() == web.keys()
    for tag in original.reader.keys():
        if tag != "head":  # Compression can change the global checksum.
            assert original.reader[tag] == web.reader[tag], tag
    assert original.getBestCmap() == web.getBestCmap()
    print(
        target.name,
        len(web.getBestCmap()),
        "characters",
        len(web.getGlyphOrder()),
        "glyphs",
    )
