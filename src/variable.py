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
import ornaments
from fontTools.ttLib.tables.ttProgram import Program

HEBREW_SCALE = 690 / 760
AXES = [
    ("wght", 250, 400, 700, "Weight"),
    ("DRIP", 0, 40, 100, "Drip"),
    ("SPLT", 0, 60, 100, "Splatter"),
]
from string import ascii_letters, digits
from fontTools.varLib.models import VariationModel

ALTS = ascii_letters + digits + "".join(map(chr, range(1488, 1515)))
SPARSE = "CEHLMOPRSTWacehmnorsw0247אטכמפשרת"
STYLES = [
    ("Regular", 400, 40, 60),
    ("Gentle", 400, 0, 0),
    ("Melt", 400, 23, 40),
    ("Drool", 400, 100, 80),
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


STREAM_POINTS = 21
STREAM_TIP = 11


def stream(x, y, tip, r, neck, shoulder):
    # Pendant liquid just before pinch-off. Let the thread flare into the
    # lower bowl over a long slope. Two 45-degree arcs round each quadrant.
    height = y - tip
    reach = min(1, max(0, (height / r - 3.5) / 4.5))
    radius = min(r * 1.08, height * 0.265)
    depth = radius * (0.94 + 0.09 * reach)
    join = tip + min(0.83 * height, (2.65 + 1.52 * reach) * radius)
    waist = neck * (0.70 - 0.17 * reach) * r
    upper = join - 0.19 * (join - tip - depth)
    lower = tip + depth + 0.32 * (join - tip - depth)
    mid = 0.70710678
    handle = 0.41421356

    def flank(sign):
        inner = x + sign * waist
        outer = x + sign * radius
        return [
            (inner, join + 0.42 * (y - join)),
            (inner, join),
            (inner, upper),
            ((inner + outer) / 2, (upper + lower) / 2),
            (outer, lower),
            (outer, tip + depth),
            (outer, tip + depth * (1 - handle)),
            (x + sign * radius * mid, tip + depth * (1 - mid)),
            (x + sign * radius * handle, tip),
        ]

    return [
        (x - shoulder * r, y),
        (x + shoulder * r, y),
        *flank(1),
        (x, tip),
        *reversed(flank(-1)),
    ]


def curve(pen, pts):
    pen.moveTo(pts[0])
    pen.lineTo(pts[1])
    for i in range(2, len(pts) - 1, 2):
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
    if c in ("i", "l"):
        # Use the two authored roots, with the longer pull on the left.
        return sorted(sites)
    if c == "א":
        # Hang from the feet only, leaving the centre of the diagonal open.
        return [min(sites), max(sites)]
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
    # Hang the outer C drip from the underside, clear of the steep side.
    if c == "C" and len(chosen) == 3:
        i = min(range(3), key=lambda j: chosen[j][0])
        target = chosen[i][0] + 78
        chosen[i] = min(sites, key=lambda pt: abs(pt[0] - target) + max(0, pt[1] - 110))
    return chosen


def make(p, anchors, alt, advance, amount, bold_limit, c, guides, offset):
    pen = TTGlyphPen(None)
    p.draw(Cu2QuPen(pen, 1))
    count = len(pen.points)
    sites = plan(p, anchors, c)
    seed = ord(c[0])
    if c in ALTS:
        assert len(sites) == (2 if c in "ilא" else 3), (c, sites)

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
            key=lambda a: hypot(3 * (a[0] - x), a[1] - edge - 58),
            default=(x, edge + 55),
        )

    # Measure from the actual lower edge under each embedded root.
    # Keep its x coordinate fixed from the shoulder through the tip.
    def vertical_site(site):
        x, start = root(*site)
        edge = start
        while p.contains((x, edge - 4)):
            edge -= 4
        return round(x), edge, start

    custom = ornaments.STREAMS.get(c)
    sites = (
        ornaments.sites(p, offset, custom)
        if custom
        else [vertical_site(site) for site in sites]
    )

    # A glyph-specific rhythm of long pulls, short beads and fine threads.
    # The sample words get hand-spaced length and radius contrasts.
    accents = {
        "i": ((250, 32), (108, 21)),
        "l": ((250, 32), (108, 21)),
        "א": ((292, 34), (115, 28)),
        "ץ": ((180, 42), (309, 46), (96, 22)),
        "C": ((361, 46), (125, 34), (116, 24)),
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
    # Preserve neck widths from the original set of profiles.
    for _ in sites:
        rng.random()
    necks = [rng.uniform(0.34, 0.52) for _ in sites]

    if c in ("i", "l"):
        necks = [0.84, 0.74]

    # Keep the original primary and Wild-only pulls. The middle slot hangs
    # inside the e aperture and between the f hook and crossbar.
    slots = (0, 2) if c in ("e", "f") else range(len(sites))
    sites = [sites[i] for i in slots]

    def jets(w, k):
        result = []
        for i, (x, edge, start) in enumerate(sites):
            distance = min(
                (abs(x - u) for j, (u, v, t) in enumerate(sites) if i != j), default=200
            )
            if custom:
                # Match the proof at Regular, keeping the small streams attached.
                _, reach, size = custom[i]
                length = reach * 8 * (0.55 + w * 0.01125)
                radius = size * 8 * (1 + 0.12 * k + (w - 40) * 0.002)
                # Secondary pulls grow out of the body as Drip rises.
                active = min(1, w / (40 if i == 1 else 50)) if i else 1
                tip = start - 6 + active * (edge - length - start + 6)
                radius = 3 + active * (radius - 3)
                shape = stream(x, start, tip, radius, 0.54 + 0.09 * k, 0.65)
                result.extend((x + round(u - x), round(v)) for u, v in shape)
                continue
            slot = slots[i]
            goal, width = profile[slot]
            low = 82 + (seed * 13) % 57
            if slot == 0:
                length = low + (goal - low) * w / 100
            elif slot == 1:
                mid = min(goal, 85 + (seed * 19) % 98)
                length = (
                    (mid + 55) * w / 50 - 55
                    if w <= 50
                    else mid + (goal - mid) * (w - 50) / 50
                )
            else:
                length = -48 if w <= 50 else -48 + (goal + 48) * (w - 50) / 50
            active = min(1, max(0, (length + 48) / 125))
            # Short heavy drips need room for a neck beneath the thicker stroke.
            r = min((43 + (width - 43) * (0.4 + 0.006 * w)), max(16, distance * 0.36))
            radius = (5 + (r - 5) * active) * (1 + k * 0.105)
            if length >= 0:
                length = min(
                    edge + 435, max(length + k * 19, 2.92 * radius + max(0, k) * 23)
                )
            tip = start - 7 if length < 0 else edge - length
            neck = necks[slot] * (1 - 0.10 * max(0, k))
            light = 1 + 0.30 * min(k, 0)
            shape = stream(x, start, tip, radius, neck * light, 0.95 * light)
            result.extend((x + round(u - x), round(v)) for u, v in shape)
        return result

    def origin(w, k):
        if c == ornaments.SPLAT:
            # Spray from the impact center rather than the hanging streams.
            return offset + 8 * 52, 8 * 48
        x = jets(w, k)[STREAM_TIP][0] if sites else advance // 2
        low = min([round(p.bounds[1]) - round(22 * k)] + [y for x, y in jets(w, k)])
        return round(x), low

    # A separate seed keeps the attached streams unchanged. Gaps are measured
    # down from the lowest ink so each trail follows its letter as DRIP changes.
    rain = Random(11731 + seed)
    home = origin(40, 0)[0]
    side = rain.choice((-1, 1))
    if home < 175:
        side = 1
    if advance - home < 175:
        side = -1
    # Primary radius, fall, aspect, drift, companion offset, fall and radius.
    trails = {
        "C": (30, 96, 2.95, -12, -182, 39, 21),
        "r": (48, 53, 2.91, 8, 131, 117, 24),
        "a": (39, 68, 2.47, -5, 167, 32, 28),
        "z": (28, 129, 3.18, 16, -188, 44, 40),
        "D": (52, 42, 2.56, -9, 219, 105, 22),
        "o": (33, 103, 2.65, 4, -121, 43, 20),
        "p": (43, 60, 3.16, 8, 251, 34, 27),
        "ט": (30, 39, 2.6, 6, 173, 105, 36),
        "י": (24, 89, 3.6, -10, -100, 39, 16),
        "פ": (36, 103, 2.86, -14, 204, 40, 23),
        "מ": (39, 46, 2.65, 8, 211, 120, 29),
        "ש": (52, 38, 2.58, 9, -162, 100, 19),
        "ו": (29, 104, 3.15, -15, -110, 32, 20),
        "ג": (44, 74, 2.98, 14, -238, 123, 26),
        "א": (34, 108, 2.62, -5, 510, 38, 24),
    }
    primary, fall, aspect, drift, spread, lag, companion = trails.get(
        c,
        (
            rain.randint(26, 52),
            rain.randint(34, 119),
            rain.uniform(2.42, 3.28),
            rain.randint(-16, 16),
            side * rain.randint(119, 224),
            rain.randint(31, 143),
            rain.randint(17, 39),
        ),
    )
    onset = rain.choice((60, 63, 66)) if c in SPARSE else rain.choice((76, 80, 84))
    tilt = rain.uniform(-0.34, 0.34)
    satellite_tilt = rain.uniform(-0.63, 0.63)
    satellite_aspect = rain.uniform(2.22, 3.19)
    spread = round(max(65 - home, min(advance - 65 - home, spread)))
    # Restrict the horizontal drift in narrow glyphs.
    if abs(spread - drift) < 102:
        spread = 102 * (1 if home < advance / 2 else -1) + drift

    def beads(d, k):
        size = 1 + 0.115 * k
        wet = d / 100

        def bead(x, gap, r, ratio, shear):
            # Keep a generous gap and stay inside the descender allowance.
            height = min(r * ratio, 262 - gap)
            return [
                (x + u * r + shear * r * (1 + v / 2.8), -gap + v * height / 2.8)
                for u, v in droplet(0, 0, 1)
            ]

        strength = min(1, d / 25)
        if c == ornaments.SPLAT:
            # Rotate the same teardrop so its narrow end points into the pool.
            def spray(dx, dy, radius):
                length = hypot(dx, dy)
                points = []
                for u, v in droplet(0, 0, radius * size):
                    a, lateral = 1 + (wet * 38 - v) / length, -u / length
                    points.append(
                        (round(dx * a + dy * lateral), round(dy * a - dx * lateral))
                    )
                return points

            t = max(0, (d - onset) / (100 - onset))
            return spray(320, 140, 40 * (0.45 * strength + 0.55 * wet)) + spray(
                -291, 208, 32 * t**0.39
            )
        if custom:
            # Isolated ornaments have no adjacent letters to change the rhythm.
            # Make the first drop grow more visibly between 25 and 100.
            r = primary * size * (strength * 0.4 + wet * 0.6)
        else:
            r = primary * size * (strength * 0.8 + wet * 0.2)
        out = bead(drift * wet, fall * (0.78 + 0.22 * wet), r, aspect, tilt)
        t = max(0, (d - onset) / (100 - onset))
        out += bead(
            spread,
            lag * (0.82 + 0.18 * t),
            companion * size * t**0.39,
            satellite_aspect,
            satellite_tilt,
        )
        if c in "rRש7":
            # Offset, low splash. Its high lobe leans away from the main bead.
            t = max(0, (d - 85) / 15) * size
            direction = 1 if spread > 0 else -1
            splash = direction * (146 if c in "r7" else 159)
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
            ]:
                out.append((splash + (u + 0.27 * v * direction) * t, -242 + v * t))
        return [(round(x), round(y)) for x, y in out]

    hebrew = "א" <= c <= "ת"

    def scaled(value):
        return round(value * HEBREW_SCALE)

    def decoration(w, d, k):
        pts = jets(w, k)
        if hebrew:
            # Round each master before computing deltas so retracted drops
            # collapse exactly. Keep mirrored points centered on each tip.
            for i in range(0, len(pts), STREAM_POINTS):
                axis = pts[i + STREAM_TIP][0]
                pts[i:i + STREAM_POINTS] = [
                    (scaled(axis) + scaled(x - axis), scaled(y))
                    for x, y in pts[i:i + STREAM_POINTS]
                ]
        if alt:
            x, y = origin(w, k)
            drops = beads(d, k)
            if hebrew:
                x, y = scaled(x), scaled(y)
                drops = [(scaled(u), scaled(v)) for u, v in drops]
            pts.extend((x + u, y + v) for u, v in drops)
        return pts

    default = decoration(40, 60, 0)
    for i in range(len(sites)):
        curve(pen, default[STREAM_POINTS * i : STREAM_POINTS * (i + 1)])
    if alt:
        tail = default[STREAM_POINTS * len(sites) :]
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
    if c == ornaments.IRON_DRIP:
        # Offset both strokes equally at the angled joins. The averaged
        # normal alone would taper the handle and sole toward the heel.
        normals = [
            (x / max(0.35, x * x + y * y), y / max(0.35, x * x + y * y))
            for x, y in normals
        ]
    # Independent DRIP and SPLT masters share a weight correction at each knot.
    # Keeping the point order fixed lets the streams retract into the body.
    if sites or alt:
        samples = []
        locations = []
        knots = [(40, 60), (0, 60), (50, 60), (100, 60)]
        if alt:
            knots += [(40, d) for d in sorted({0, 25, onset, 75, 85, 100} - {60})]
        for k in [0, -1, 1]:
            for w, d in knots:
                locations.append(
                    {
                        tag: value
                        for tag, value in [
                            ("wght", k),
                            ("DRIP", (w - 40) / (40 if w < 40 else 60)),
                            ("SPLT", (d - 60) / (60 if d < 60 else 40)),
                        ]
                        if value
                    }
                )
                samples.append(decoration(w, d, k))
        model = VariationModel(locations, axisOrder=["wght", "DRIP", "SPLT"])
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
    # Weight may expand laterally at the alignment zones, but never move
    # the top of a cap, accent or Hebrew letter. Fade in vertical offsets
    # away from the guides so inner edges still gain stroke weight.
    if guides:

        def scale(y):
            distance = min(abs(y - guide) for guide in guides)
            t = min(1, max(0, (distance - 24) / 95))
            return t * t * (3 - 2 * t)

        normals = [(nx, ny * scale(y)) for (nx, ny), (_, y) in zip(normals, base)]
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
        if hebrew:
            var.coordinates[:count] = [
                (scaled(x), scaled(y)) for x, y in var.coordinates[:count]
            ]
            shift = scaled(shift)
        var.coordinates[count:-4] = [
            (x + shift, y) for x, y in var.coordinates[count:-4]
        ]
        var.coordinates[-3] = (shift * 2, 0)
    if hebrew:
        glyph.coordinates[:count] = [(scaled(x), scaled(y)) for x, y in base[:count]]
        glyph.recalcBounds(None)
        advance = scaled(advance)
    return glyph, variations, (advance, getattr(glyph, "xMin", 0))


def hint_flats(glyph, body_contours):
    """Grid-fit long horizontal edges at text sizes, leaving drips untouched."""
    lines = []
    start = 0
    for end in glyph.endPtsOfContours[:body_contours]:
        for i in range(start, end + 1):
            j = start if i == end else i + 1
            x, y = glyph.coordinates[i]
            u, v = glyph.coordinates[j]
            if y == v and abs(x - u) > 180 and glyph.flags[i] & glyph.flags[j] & 1:
                lines.extend([f"PUSHB[] {i}", "MDAP[1]", f"PUSHB[] {j}", "ALIGNRP[]"])
        start = end + 1
    assert lines
    glyph.program = Program()
    glyph.program.fromAssembly(
        [
            "SVTCA[0]",
            "MPPEM[]",
            "PUSHB[] 16",
            "GTEQ[]",
            "MPPEM[]",
            "PUSHB[] 48",
            "LTEQ[]",
            "AND[]",
            "IF[]",
            *lines,
            "IUP[0]",
            "EIF[]",
        ]
    )


def build():
    data = json.loads(
        subprocess.check_output(["node", b.SRC / "outlines.cjs", "Variable"])
    )
    g = {c: b.draw(d) for c, (d, _) in data.items()}
    jets = {c: j for c, (_, j) in data.items()}
    b.symbols(g, "Variable", jets)
    anchors = {c: anchors_for(g[c], j) for c, j in jets.items()}
    b.extend(g)
    g.update(ornaments.drawings())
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
        bearing = ornaments.BEARINGS.get(c, 53)
        advance = (
            width if c in tabular else round(r - l) + 2 * bearing if len(p) else 350
        )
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
        if c == ornaments.IRON_DRIP:
            amount = 1
        elif c in ornaments.ORIGINALS or c == "❀":
            amount = 0.30
        guides = ()
        if c.isupper() or (len(c) == 1 and 1488 <= ord(c) <= 1514):
            # Keep the underlying cap aligned even when a mark is taller.
            stem = g.get(unicodedata.normalize("NFD", c)[0], p)
            guides = (bottom, top, stem.bounds[1], stem.bounds[3])
        for alt in [False, True] if c in ALTS or c in ornaments.LIQUID else [False]:
            n = name + (".drop" if alt else "")
            glyphs[n], variations[n], metrics[n] = make(
                b.move(p, offset),
                selected,
                alt,
                advance,
                amount,
                {"s": 9, "e": 12}.get(base, 22),
                base,
                guides,
                offset,
            )
            if c in "□■△▲←→" + ornaments.IRON_DRIP:
                hint_flats(glyphs[n], len(p))
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cm)
    fb.setupGlyf(glyphs)
    fb.font["maxp"].maxStackElements = 3
    fb.font["maxp"].maxSizeOfInstructions = max(
        len(g.program.getBytecode()) for g in glyphs.values() if g.numberOfContours
    )
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1150, descent=-730, lineGap=0)
    fb.setupNameTable(
        dict(
            copyright=b.COPY,
            familyName="Tip Tipa Variable",
            styleName="Regular",
            fullName="Tip Tipa Variable Regular",
            psName="TipTipaVariable-Regular",
            version="Version 2.012",
            uniqueFontIdentifier="2.012;TBIG;TipTipaVariable-Regular",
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
    fb.font["head"].fontRevision = 2.012
    fb.setupFvar(
        AXES,
        [
            dict(stylename=n, location=dict(wght=w, DRIP=a, SPLT=d))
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
                    ["Gentle", "Regular", "Drool"],
                    ["No Splatter", "Regular", "Splash"],
                ],
            )
        ]
    )
    fb.setupGvar(variations)
    b.features(
        fb.font,
        cm,
        ALTS,
        "Wild",
        sparse=SPARSE,
        symbols=ornaments.LIQUID,
        hebrew_scale=HEBREW_SCALE,
        symbol_kerns=ornaments.kern_pairs,
    )
    table = fb.font["GSUB"].table
    table.Version = 0x00010001
    entries = [
        (i, r.Feature)
        for i, r in enumerate(table.FeatureList.FeatureRecord)
        if r.FeatureTag == "calt"
    ]
    rules = []
    # Symbols run first at every positive density, followed by Sparse,
    # Medium and Dense as the SPLT axis increases.
    for lo, hi, n in [(-1, -1, 0), (-1, -0.34, 2), (0.625, 1, 4)]:
        records = []
        for i, feature in entries:
            assert len(feature.LookupListIndex) == 4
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
        feature.LookupListIndex = feature.LookupListIndex[:3]
        feature.LookupCount = 3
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
