"""Build a variable TrueType font from Tip Tipa's skeletons and stream anchors."""

import json, subprocess, unicodedata
from zipfile import ZipFile, ZIP_DEFLATED
from math import hypot
from random import Random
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
from string import ascii_letters, digits
from fontTools.varLib.models import VariationModel

ALTS = ascii_letters + digits + "".join(map(chr, range(1488, 1515)))
SPARSE = "CEHLMOPRSTWacehmnorsw0247אטכמפשרת"
STYLES = [
    ("Regular", 400, 40, 60),
    ("Gentle", 400, 0, 0),
    ("Melt", 400, 23, 40),
    ("Wild", 400, 100, 80),
    ("Splash", 400, 100, 100),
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


def stream(x, y, tip, r, neck):
    # Bulb curvature follows its radius, independent of the length of the stem.
    bulb = min(r * 1.08, (y - tip) * 0.285)
    join = tip + 2.28 * bulb
    return [
        (x - 0.95 * r, y),
        (x + 0.95 * r, y),
        (x + neck * r, join + 0.32 * (y - join)),
        (x + neck * r, join),
        (x + r, tip + 1.56 * bulb),
        (x + r, tip + bulb),
        (x + r, tip),
        (x, tip),
        (x - r, tip),
        (x - r, tip + bulb),
        (x - r, tip + 1.56 * bulb),
        (x - neck * r, join),
        (x - neck * r, join + 0.32 * (y - join)),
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


def plan(p, anchors, c):
    if not anchors:
        return []
    # Follow the underside of the ink. Prefer authored sites and use the
    # widest remaining opening for narrow glyphs that had only two jets.
    sites = []

    def site(x, y, end):
        while p.contains((x, y - 4)):
            y -= 4
        return (x, y, end)

    for point in anchors:
        sites.append(site(*point))
    chosen = [sites[0]]
    if c in ALTS:
        l, bottom, r, top = p.bounds
        for x in range(round(l) + 45, round(r) - 42, 14):
            for y in range(round(bottom) + 45, round(top), 14):
                if all(
                    p.contains((x + i, y + j))
                    for i, j in [(0, 0), (40, 0), (-40, 0), (0, 40), (0, -40)]
                ):
                    sites.append(site(x, y, y - 135))
                    break
    # Choose an off-centre interval for each satellite. Keep the same
    # positions across masters so a drip grows from a stable attachment.
    rng = Random(ord(c[0]) * 103)
    while len(chosen) < 3 and len(sites) > len(chosen):

        requested = rng.randint(122, 305)
        favor = rng.choice((-1, 1))

        def score(a):
            gap = min(abs(a[0] - u) for u, v, z in chosen)
            return (
                min(gap, requested)
                - 0.27 * max(0, gap - requested)
                + favor * (a[0] - chosen[0][0]) * 0.048
                + (16 if a in sites[: len(anchors)] else 0)
                - max(0, a[1] - 200) * 0.15
            )

        options = [a for a in sites if a not in chosen]
        if not options:
            break
        chosen.append(max(options, key=score))
    # On single stems, put the three tips on a small fan.
    if (
        c in ALTS
        and len(chosen) == 3
        and min(
            abs(x - u) for i, (x, y, z) in enumerate(chosen) for u, v, t in chosen[:i]
        )
        < 66
    ):
        x, y, z = chosen[0]
        l, _, r, _ = p.bounds
        if r - l < 280:
            x = round((l + r) / 2)
            chosen = [(x, y, z), (x - 58, y, y - 97), (x + 58, y, y - 60)]
    return chosen


def make(p, anchors, alt, advance, amount, bold_limit, c):
    pen = TTGlyphPen(None)
    p.draw(Cu2QuPen(pen, 1))
    count = len(pen.points)
    sites = plan(p, anchors, c)
    seed = ord(c[0])
    if c in ALTS:
        assert len(sites) == 3, (c, sites)

    # Anchor each root well inside the stroke, including on a sloped join.
    def root(x, edge, end):
        options = (
            (x + dx, edge + dy) for dy in range(48, 155, 8) for dx in range(-72, 73, 8)
        )
        valid = (
            (u, v)
            for u, v in options
            if all(
                p.contains((u + i, v + j))
                for i, j in (
                    (0, 0),
                    (47, 0),
                    (-47, 0),
                    (0, 47),
                    (0, -47),
                    (32, 32),
                    (-32, 32),
                    (32, -32),
                    (-32, -32),
                )
            )
        )
        return min(
            valid,
            key=lambda a: hypot(a[0] - x, a[1] - edge - 58),
            default=(x, edge + 55),
        )

    roots = [root(*site) for site in sites]

    # A glyph-specific rhythm of long pulls, short beads and fine threads.
    # The sample words get hand-spaced length and radius contrasts.
    accents = {
        "C": ((361, 46), (125, 34), (88, 24)),
        "r": ((212, 52), (101, 26), (153, 30)),
        "a": ((258, 29), (173, 56), (99, 23)),
        "z": ((395, 37), (111, 30), (208, 48)),
        "y": ((195, 43), (127, 26), (84, 22)),
        "D": ((295, 56), (162, 29), (95, 25)),
        "o": ((378, 35), (115, 29), (182, 50)),
        "p": ((166, 35), (254, 46), (81, 24)),
        "s": ((198, 52), (132, 25), (95, 30)),
        "ט": ((281, 50), (125, 26), (91, 32)),
        "י": ((192, 34), (88, 27), (112, 21)),
        "פ": ((392, 38), (139, 42), (89, 22)),
        "ה": ((204, 51), (116, 31), (160, 25)),
        "מ": ((297, 31), (151, 49), (87, 22)),
        "ש": ((379, 55), (128, 25), (211, 38)),
        "ו": ((162, 34), (89, 21), (119, 23)),
        "ג": ((296, 39), (156, 48), (99, 24)),
        "ע": ((219, 55), (103, 30), (172, 24)),
    }
    rng = Random(seed + 571)
    profile = accents.get(
        c,
        (
            (rng.randint(185, 402), rng.randint(31, 58)),
            (rng.randint(99, 252), rng.randint(25, 50)),
            (rng.randint(79, 196), rng.randint(22, 43)),
        ),
    )
    lean = [rng.uniform(-1, 1) for _ in sites]
    necks = [rng.uniform(0.34, 0.52) for _ in sites]

    def jets(w, k):
        result = []
        for i, (x, edge, end) in enumerate(sites):
            center, start = roots[i]
            distance = min(
                (abs(x - u) for j, (u, v, t) in enumerate(sites) if i != j), default=200
            )
            goal, width = profile[i]
            low = 82 + (seed * 13) % 57
            if i == 0:
                length = low + (goal - low) * w / 100
            elif i == 1:
                mid = min(goal, 85 + (seed * 19) % 98)
                length = (
                    (mid + 55) * w / 50 - 55
                    if w <= 50
                    else mid + (goal - mid) * (w - 50) / 50
                )
            else:
                length = -48 if w <= 50 else -48 + (goal + 48) * (w - 50) / 50
            active = min(1, max(0, (length + 48) / 125))
            room = min(1, max(0, (distance - 65) / 135))
            drift = lean[i] * room * w * 0.28
            # Short heavy drips need room for a neck beneath the thicker stroke.
            r = min((43 + (width - 43) * (0.4 + 0.006 * w)), distance * 0.36)
            radius = (5 + (r - 5) * active) * (1 + k * 0.105)
            if length >= 0:
                length = min(
                    edge + 435, max(length + k * 19, 2.92 * radius + max(0, k) * 23)
                )
            tip = start - 7 if length < 0 else edge - length
            neck = necks[i] * (1 - 0.10 * max(0, k))
            shape = stream(x, start, tip, radius, neck)
            for j, (u, v) in enumerate(shape):
                progress = min(1, (start - v) / max(1, start - tip) * 1.6) * active
                taper = 0.3 if k < 0 and j in (0, 1, 2, 3, 11, 12) else 0
                result.append(
                    (
                        round(
                            x
                            + (u - x) * (1 + taper * k)
                            + (center - x) * (1 - progress)
                            + drift * progress
                        ),
                        round(v),
                    )
                )
        return result

    def origin(w, k):
        x = jets(w, k)[7][0] if sites else advance // 2
        low = min([round(p.bounds[1]) - round(22 * k)] + [y for x, y in jets(w, k)])
        return round(x), low

    def beads(d, k):
        side = 1 if origin(40, 0)[0] < advance / 2 else -1
        size = 1 + 0.12 * k
        r = (min(d, 25) * 1.72 + max(0, d - 25) * 0.17) * size
        out = droplet(0, -39 - 0.36 * d, r)
        onset = 60 if c in SPARSE else 76
        t = max(0, (d - onset) / (100 - onset))
        out += droplet(side * 126, -31 - 23 * t, 36 * size * t**0.7)
        if c in "rRש7":
            # A low, lobed splash under a few letters at the wettest end.
            t = max(0, (d - 85) / 15) * size
            out += [
                (side * 147 + u * t, -241 + v * t)
                for u, v in [
                    (0, 9),
                    (25, 46),
                    (22, 10),
                    (80, 25),
                    (41, 0),
                    (86, -19),
                    (0, -18),
                    (-76, -18),
                    (-41, 0),
                    (-72, 30),
                    (-21, 11),
                    (-28, 55),
                ]
            ]
        return [(round(x), round(y)) for x, y in out]

    def ornaments(w, d, k):
        pts = jets(w, k)
        if alt:
            x, y = origin(w, k)
            pts.extend((x + u, y + v) for u, v in beads(d, k))
        return pts

    default = ornaments(40, 60, 0)
    for i in range(len(sites)):
        curve(pen, default[13 * i : 13 * i + 13])
    if alt:
        tail = default[13 * len(sites) :]
        for pts in (tail[:8], tail[8:16], tail[16:]):
            if not pts:
                continue
            pen.moveTo(pts[0])
            for i in range(1, len(pts) - 1, 2):
                pen.qCurveTo(*pts[i : i + 2])
            pen.qCurveTo(pts[-1], pts[0])
            pen.closePath()
    glyph = pen.glyph()
    glyph.recalcBounds(None)
    if sites:
        glyph.flags[0] |= flagOverlapSimple
    base = list(glyph.coordinates)
    assert base[count:] == default
    variations = []
    normals = normal_offsets(glyph)[:count]
    # Independent WILD and DROP masters share a weight correction at each knot.
    # Keeping the point order fixed lets the streams retract into the body.
    if sites or alt:
        samples = []
        locations = []
        knots = [(40, 60), (0, 60), (50, 60), (100, 60)]
        if alt:
            knots += [(40, d) for d in [0, 25, 75, 76, 85, 100]]
        for k in [0, -1, 1]:
            for w, d in knots:
                locations.append(
                    {
                        tag: value
                        for tag, value in [
                            ("wght", k),
                            ("WILD", (w - 40) / (40 if w < 40 else 60)),
                            ("DROP", (d - 60) / (60 if d < 60 else 40)),
                        ]
                        if value
                    }
                )
                samples.append(ornaments(w, d, k))
        model = VariationModel(locations, axisOrder=["wght", "WILD", "DROP"])
        deltas = []
        for index, weights in enumerate(model.deltaWeights):
            diff = [list(pt) for pt in samples[model.reverseMapping[index]]]
            for other, scalar in weights.items():
                for pt, (dx, dy) in zip(diff, deltas[other]):
                    pt[0] -= scalar * dx
                    pt[1] -= scalar * dy
            deltas.append([(round(x), round(y)) for x, y in diff])
        for support, delta in zip(model.supports[1:], deltas[1:]):
            if any(x or y for x, y in delta):
                variations.append(
                    TupleVariation(support, [(0, 0)] * count + delta + [(0, 0)] * 4)
                )
    for side, dist in [(-1, -30), (1, 22)]:
        dist = min(bold_limit, round(dist * amount))
        shift = round(dist * 0.78)
        if not dist:
            continue
        axes = {"wght": (-1, -1, 0) if side < 0 else (0, 1, 1)}
        var = next((v for v in variations if v.axes == axes), None)
        if var is None:
            var = TupleVariation(axes, [(0, 0)] * (len(base) + 4))
            variations.append(var)
        var.coordinates[:count] = [
            (shift + round(dist * nx), round(dist * ny)) for nx, ny in normals
        ]
        var.coordinates[count:-4] = [
            (x + shift, y) for x, y in var.coordinates[count:-4]
        ]
        var.coordinates[-3] = (shift * 2, 0)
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
                base,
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
                    ["Gentle", "Regular", "Wild"],
                    ["No Drops", "Regular", "Splash"],
                ],
            )
        ]
    )
    fb.setupGvar(variations)
    b.features(fb.font, cm, ALTS, "Wild", sparse=SPARSE)
    table = fb.font["GSUB"].table
    table.Version = 0x00010001
    entries = [
        (i, r.Feature)
        for i, r in enumerate(table.FeatureList.FeatureRecord)
        if r.FeatureTag == "calt"
    ]
    rules = []
    for lo, hi, n in [(-1, -1, 0), (-1, -0.34, 1), (0.625, 1, 3)]:
        records = []
        for i, feature in entries:
            assert len(feature.LookupListIndex) == 3
            records.append(
                featureVars.buildFeatureTableSubstitutionRecord(
                    i, feature.LookupListIndex[:n]
                )
            )
        rules.append(
            featureVars.buildFeatureVariationRecord(
                [featureVars.buildConditionTable(2, lo, hi)], records
            )
        )
    for _, feature in entries:
        feature.LookupListIndex = feature.LookupListIndex[:2]
        feature.LookupCount = 2
    table.FeatureVariations = featureVars.buildFeatureVariations(rules)
    fb.save(b.OUT / "TipTipa-VF.ttf")
    web = b.TTFont(b.OUT / "TipTipa-VF.ttf")
    web.flavor = "woff2"
    web.save(b.OUT / "docs/TipTipa-VF.woff2")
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
