"""Create installable companions from the hinted original fonts."""

from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

root = Path(__file__).resolve().parent.parent
for style in ("Regular", "Melt", "Wild"):
    font = TTFont(root / f"TipTipa-{style}.otf", recalcTimestamp=False)
    options = subset.Options()
    options.layout_features = ["kern"]
    options.name_IDs = ["*"]
    options.name_languages = ["*"]
    options.glyph_names = True
    options.notdef_outline = True
    options.hinting = True
    keep = subset.Subsetter(options)
    keep.populate(unicodes=font.getBestCmap().keys())
    keep.subset(font)
    if "GSUB" in font:
        assert not font["GSUB"].table.LookupList.Lookup
        del font["GSUB"]
    family = "Tip Tipa No Drops"
    full = f"{family} {style}"
    ps = f"TipTipaNoDrops-{style}"
    names = font["name"]
    for record in list(names.names):
        value = {
            1: family if style == "Regular" else full,
            3: font["name"].getDebugName(3).rsplit(";", 1)[0] + ";" + ps,
            4: full,
            6: ps,
            16: "טיפ טיפה ללא טיפות נפרדות" if record.langID == 0x40D else family,
        }.get(record.nameID)
        if value:
            names.setName(
                value, record.nameID, record.platformID, record.platEncID, record.langID
            )
    cff = font["CFF "].cff
    cff.fontNames[0] = ps
    cff.topDictIndex[0].FamilyName = family
    cff.topDictIndex[0].FullName = full
    font.save(root / (ps + ".otf"))
