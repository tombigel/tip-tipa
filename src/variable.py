"""Build a variable TrueType font from Tip Tipa's skeletons and stream anchors."""

import json, subprocess, unicodedata
from zipfile import ZipFile, ZIP_DEFLATED
from math import hypot
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple
from fontTools.varLib import featureVars
import build as b

AXES = [
    ("wght", 250, 400, 700, "Weight"),
    ("WILD", 0, 40, 100, "Wildness"),
    ("DROP", 0, 60, 100, "Drops"),
]
ALTS = "CEHLMOPRSTWacehmnorsw0247אטכמפשרת"
STYLES = [
    ("Regular", 400, 40, 60),
    ("Clean", 400, 0, 0),
    ("Melt", 400, 23, 40),
    ("Wild", 400, 100, 80),
    ("Light", 250, 40, 60),
    ("Bold", 700, 40, 60),
]


def normal_offsets(glyph):
    # Average nearby tangents to avoid amplifying minute changes in the traced grid.
    offsets = []
    start = 0
    for end in glyph.endPtsOfContours:
        pts = glyph.coordinates[start : end + 1]
        start = end + 1
        for i, (x, y) in enumerate(pts):

            def direction(step):
                for j in range(1, len(pts)):
                    a, d = pts[(i + step * j) % len(pts)]
                    length = hypot(a - x, d - y)
                    if length >= 32:
                        return step * (a - x) / length, step * (d - y) / length
                return 0, 0

            dx, dy = direction(1)
            ax, ay = direction(-1)
            offsets.append((-(dy + ay) / 2, (dx + ax) / 2))
    return offsets


def stream(x, y, tip, r):
    # Clockwise overlapping quadratic contour. A retracted stream sits inside the stroke.
    length = y - tip
    return [
        (x - r, y),
        (x + r, y),
        (x + 0.48 * r, y - 0.35 * length),
        (x + 0.62 * r, y - 0.54 * length),
        (x + r, tip + 0.21 * length),
        (x + r, tip + 0.16 * length),
        (x + r, tip),
        (x, tip),
        (x - r, tip),
        (x - r, tip + 0.16 * length),
        (x - r, tip + 0.21 * length),
        (x - 0.62 * r, y - 0.54 * length),
        (x - 0.48 * r, y - 0.35 * length),
    ]


def curve(pen, pts):
    pen.moveTo(pts[0])
    pen.lineTo(pts[1])
    for i in range(2, 12, 2):
        pen.qCurveTo(*pts[i : i + 2])
    pen.qCurveTo(pts[-1], pts[0])
    pen.closePath()


def droplet(x, y, r):
    return [
        (x, y),
        (x + r, y - 1.2 * r),
        (x + r, y - 1.8 * r),
        (x + r, y - 2.8 * r),
        (x, y - 2.8 * r),
        (x - r, y - 2.8 * r),
        (x - r, y - 1.8 * r),
        (x - r, y - 1.2 * r),
    ]


def anchors_for(p, jets):
    found = []
    for x, y, end in jets:
        # Move an edge anchor just inside the ink, including at the light end.
        options = ((x + i, y + j) for i in range(-50, 51, 5) for j in range(-45, 61, 5))

        def inside(u, v):
            return all(
                p.contains((u + i, v + j))
                for i, j in ((0, 0), (-39, 0), (39, 0), (0, 39), (0, -39))
            )

        pos = min(
            ((u, v) for u, v in options if inside(u, v)),
            key=lambda z: hypot(z[0] - x, z[1] - y),
            default=None,
        )
        if pos:
            found.append((*pos, end))
    return sorted(found, key=lambda a: a[2])


def make(p, anchors, alt, advance, amount, bold_limit):
    pen = TTGlyphPen(None)
    p.draw(Cu2QuPen(pen, 1))
    count = len(pen.points)

    # The first two streams retain a rounded regular silhouette. Secondary
    # streams emerge only in the upper half of the wildness range.
    def streams(w):
        result = []
        for i, (x, y, end) in enumerate(anchors):
            r = 53 if end <= -100 else 42
            if w == 100:
                tip = end - r
            elif w == 23 and i == 0:
                tip = y - 0.68 * (y - end + r)
                r *= 0.69
            elif w == 40 and (
                i == 0
                or (i == 1 and len(anchors) >= 4 and abs(x - anchors[0][0]) > 135)
            ):
                tip = y - 0.77 * (y - end + r)
                r *= 0.89
            else:
                tip = y - 8
                r = 5
            result.append(stream(x, y, tip, r))
        return result

    def bead(w, d):
        jets = streams(w)
        x, y = min(
            [min(p.points, key=lambda pt: pt[1])] + [s[7] for s in jets],
            key=lambda pt: pt[1],
        )
        # Keep the detached drop on a single plumb line throughout interpolation.
        x = round(anchors[0][0] if anchors else x)
        y = round(y)
        side = 1 if x < advance / 2 else -1
        main = droplet(x, y - 28 - round(0.55 * d), d * 0.69)
        # Store a collapsed satellite until the last 22% of DROP.
        satellite = droplet(x + side * 139, y - 47, 0)
        return main + satellite

    for pts in streams(40):
        curve(pen, pts)
    if alt:
        drops = bead(40, 60)
        for pts in (drops[:8], drops[8:]):
            pen.moveTo(pts[0])
            for i in (1, 3, 5):
                pen.qCurveTo(*pts[i : i + 2])
            pen.qCurveTo(pts[-1], pts[0])
            pen.closePath()
    glyph = pen.glyph()
    glyph.recalcBounds(None)
    if anchors:
        glyph.flags[0] |= flagOverlapSimple
    base = list(glyph.coordinates)
    variations = []

    def delta(tag, side, coords, width=0):
        assert len(base) == len(coords)
        diff = [(round(x) - a, round(y) - b) for (x, y), (a, b) in zip(coords, base)]
        if any(dx or dy for dx, dy in diff):
            support = (0, 1, 1) if side > 0 else (-1, -1, 0)
            variations.append(
                TupleVariation(
                    {tag: support}, diff + [(0, 0), (width, 0), (0, 0), (0, 0)]
                )
            )

    normals = normal_offsets(glyph)[:count]
    for side, dist in [(-1, -30), (1, 22)]:
        dist = min(bold_limit, round(dist * amount))
        shift = round(dist * 0.78)
        coords = [
            (x + shift + dist * nx, y + dist * ny)
            for (x, y), (nx, ny) in zip(base, normals)
        ]
        for s in streams(40):
            coords.extend((x + shift, y) for x, y in s)
        if alt:
            coords.extend((x + shift, y) for x, y in base[-16:])
        delta("wght", side, coords, shift * 2)
    for side, w, d in [(-1, 0, 0), (1, 100, 100)]:
        coords = base[:count] + [pt for s in streams(w) for pt in s]
        if alt:
            coords += bead(w, 60)
            delta("DROP", side, base[:-16] + bead(40, d))
        delta("WILD", side, coords)
    if anchors:
        # A slim intermediate master gives Melt a visible narrow neck.
        target = base[:count] + [pt for s in streams(23) for pt in s]
        clean = base[:count] + [pt for s in streams(0) for pt in s]
        if alt:
            target += bead(23, 60)
            clean += bead(0, 60)
        residual = [
            tuple(
                round(t) - b - round((round(c) - b) * 17 / 40)
                for t, b, c in zip(pt, origin, end)
            )
            for pt, origin, end in zip(target, base, clean)
        ]
        variations.append(
            TupleVariation({"WILD": (-1, -17 / 40, 0)}, residual + [(0, 0)] * 4)
        )
    if alt:
        # A smaller companion below the opposite shoulder, independent of WILD.
        extra = (
            [(0, 0)] * (len(base) - 8)
            + [(round(x), round(y)) for x, y in droplet(0, 0, 37)]
            + [(0, 0)] * 4
        )
        variations.append(TupleVariation({"DROP": (0.45, 1, 1)}, extra))
    if anchors:
        # Narrow the shoulder and neck on the light master while keeping a round tip.
        # Apply the same taper to each WILD delta to preserve retracted streams.
        taper = (
            0.33,
            0.33,
            0.38,
            0.46,
            0.80,
            0.85,
            0.85,
            1,
            0.85,
            0.85,
            0.80,
            0.46,
            0.38,
        )

        def sharpen(points):
            correction = [(0, 0)] * (len(base) + 4)
            for index in range(len(anchors)):
                first = count + 13 * index
                center = points[first + 7][0]
                for j, factor in enumerate(taper):
                    correction[first + j] = (
                        round((center - points[first + j][0]) * (1 - factor)),
                        0,
                    )
            return correction

        light = {"wght": (-1, -1, 0)}
        weight = next(v for v in variations if v.axes == light)
        weight.coordinates = [
            (dx + sx, dy)
            for (dx, dy), (sx, _) in zip(weight.coordinates, sharpen(base))
        ]
        for var in list(variations):
            if set(var.axes) == {"WILD"}:
                variations.append(
                    TupleVariation({**light, **var.axes}, sharpen(var.coordinates))
                )
    return glyph, variations, (advance, getattr(glyph, "xMin", 0))


def build():
    data = json.loads(
        subprocess.check_output(["node", b.SRC / "outlines.cjs", "Variable"])
    )
    g = {c: b.draw(d) for c, (d, _) in data.items()}
    jets = {c: j for c, (_, j) in data.items()}
    b.symbols(g, "Variable", jets)
    anchors = {c: anchors_for(g[c], j) for c, j in jets.items()}
    b.extend(g)
    g[" "] = g["\xa0"] = b.sk.Path()
    cm = {ord(c): b.UV2AGL.get(ord(c), f"uni{ord(c):04X}") for c in sorted(g)}
    g[".notdef"] = b.line("M50 45H495V730H50Z M50 45L495 730", 81)
    tabular = "0123456789+−÷×=<>±¬"
    width = max(round(g[c].bounds[2] - g[c].bounds[0]) + 106 for c in tabular)
    glyphs = {}
    variations = {}
    metrics = {}
    for c in [".notdef"] + sorted(g.keys() - {".notdef"}):
        name = ".notdef" if c == ".notdef" else cm[ord(c)]
        p = g[c]
        p.simplify(clockwise=True)
        l, bottom, r, top = p.bounds
        advance = width if c in tabular else round(r - l) + 106 if len(p) else 350
        offset = round((advance - r + l) / 2 - l)
        base = unicodedata.normalize("NFD", c)[0]
        if base not in anchors or any(
            unicodedata.combining(mark) in (202, 220)
            for mark in unicodedata.normalize("NFD", c)[1:]
        ):
            base = c
        selected = [
            (x + offset, y, z)
            for x, y, z in anchors.get(base, [])
            if p.contains((x, y))
        ]
        amount = 0 if c == chr(b.IRON) else 1 if base in data or c in tabular else 0.55
        for alt in ([False, True] if c in ALTS else [False]):
            n = name + (".drop" if alt else "")
            glyphs[n], variations[n], metrics[n] = make(
                b.move(p, offset),
                selected,
                alt,
                advance,
                amount,
                {"s": 9, "e": 12}.get(base, 22),
            )
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cm)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1150, descent=-730, lineGap=0)
    fb.setupNameTable(
        dict(
            copyright=b.COPY,
            familyName="Tip Tipa Variable",
            styleName="Regular",
            fullName="Tip Tipa Variable Regular",
            psName="TipTipaVariable-Regular",
            version="Version 2.000",
            uniqueFontIdentifier="2.000;TBIG;TipTipaVariable-Regular",
            designer=b.AUTHOR,
            manufacturer=b.AUTHOR,
            designerURL="https://tombigel.com/",
            licenseDescription="SIL Open Font License, Version 1.1",
            licenseInfoURL="https://openfontlicense.org",
            typographicFamily={"en": "Tip Tipa Variable", "he": "טיפ טיפה משתנה"},
            typographicSubfamily="Regular",
            variationsPostScriptNamePrefix="TipTipaVariable",
        ),
        mac=False,
    )
    fb.setupOS2(
        version=4,
        sTypoAscender=1150,
        sTypoDescender=-730,
        sTypoLineGap=0,
        usWinAscent=1150,
        usWinDescent=730,
        sCapHeight=round(g["H"].bounds[3]),
        sxHeight=round(g["x"].bounds[3]),
        usWeightClass=400,
        fsSelection=192,
        achVendID="TBIG",
    )
    fb.setupPost()
    fb.font["head"].fontRevision = 2.0
    fb.setupFvar(
        AXES,
        [
            dict(stylename=n, location=dict(wght=w, WILD=a, DROP=d))
            for n, w, a, d in STYLES
        ],
    )
    fb.setupStat(
        [
            dict(
                tag=t,
                name=n,
                values=[
                    dict(value=v, name=label, flags=2 if v == default else 0)
                    for v, label in zip((lo, default, hi), labels)
                ],
            )
            for (t, lo, default, hi, n), labels in zip(
                AXES,
                [
                    ["Light", "Regular", "Bold"],
                    ["Clean", "Regular", "Wild"],
                    ["No Drops", "Regular", "Large Drops"],
                ],
            )
        ]
    )
    fb.setupGvar(variations)
    b.features(fb.font, cm, ALTS, "Wild")
    # At DROP=0, bypass alternate glyphs entirely for vector export.
    table = fb.font["GSUB"].table
    table.Version = 0x00010001
    records = [
        featureVars.buildFeatureTableSubstitutionRecord(i, [])
        for i, record in enumerate(table.FeatureList.FeatureRecord)
        if record.FeatureTag == "calt"
    ]
    condition = featureVars.buildConditionTable(2, -1, -1)
    table.FeatureVariations = featureVars.buildFeatureVariations(
        [featureVars.buildFeatureVariationRecord([condition], records)]
    )
    fb.save(b.OUT / "TipTipa-VF.ttf")
    fb.font.flavor = "woff2"
    # At DROP=0, bypass alternate glyphs entirely for vector export.
    table = fb.font["GSUB"].table
    table.Version = 0x00010001
    records = [
        featureVars.buildFeatureTableSubstitutionRecord(i, [])
        for i, record in enumerate(table.FeatureList.FeatureRecord)
        if record.FeatureTag == "calt"
    ]
    condition = featureVars.buildConditionTable(2, -1, -1)
    table.FeatureVariations = featureVars.buildFeatureVariations(
        [featureVars.buildFeatureVariationRecord([condition], records)]
    )
    fb.save(b.OUT / "docs/TipTipa-VF.woff2")
    with ZipFile(b.OUT / "docs/Tip-Tipa-Variable.zip", "w", ZIP_DEFLATED) as archive:
        for file in [
            "TipTipa-VF.ttf",
            "docs/TipTipa-VF.woff2",
            "OFL.txt",
            "VARIABLE.md",
        ]:
            archive.write(b.OUT / file, b.Path(file).name)
    print(len(cm), "characters", len(glyphs), "glyphs")


if __name__ == "__main__":
    build()
