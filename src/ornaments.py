"""Monochrome symbol drawings on a 100-unit, y-down design grid."""

from math import cos, sin, radians

import build as b

STANDARD = "♡♥☆★✧✦❀✿○●□■△▲◇◆←↑→↓∞♪♫•"
ORIGINALS = "".join(map(chr, range(b.IRON + 1, b.IRON + 14)))
IRON_DRIP = ORIGINALS[-1]
SPLAT = ORIGINALS[7]
CLEAN_DROPS = ORIGINALS[5:7]
LIQUID = STANDARD + ORIGINALS.replace(CLEAN_DROPS, "")


def oval(x, y, r, h=None):
    h = h or r
    return b.draw(f"M{x - r} {y}a{r} {h} 0 1 0 {2 * r} 0a{r} {h} 0 1 0 {-2 * r} 0Z")


def rotate(p, angle):
    c, s = cos(radians(angle)), sin(radians(angle))
    return p.transform(c, s, -s, c, 50 * (1 - c + s), 50 * (1 - c - s))


def cut(p, *holes):
    return b.sk.op(p, b.merge(*holes), b.sk.PathOp.DIFFERENCE, clockwise=True)


def solid(d, w):
    return b.merge(b.draw(d), b.line(d, w))


def drawings():
    g = {}
    heart = "M50 89C43 89 7 59 7 33C7 9 33 3 50 23C67 3 93 9 93 33C93 59 57 89 50 89Z"
    star = "M50 10L63 36L91 40L70 60L75 88L50 75L25 88L30 60L9 40L37 36Z"
    sparkle = "M50 9Q57 43 91 50Q57 57 50 91Q43 57 9 50Q43 43 50 9Z"
    for pair, d, w in [
        ("♡♥", heart, 12),
        ("☆★", star, 12),
        ("✧✦", sparkle, 10),
        ("□■", "M16 16H84V84H16Z", 15),
        ("△▲", "M50 13L91 83H9Z", 14),
        ("◇◆", "M50 9L91 50L50 91L9 50Z", 14),
    ]:
        g[pair[0]] = b.line(d, w)
        g[pair[1]] = solid(d, w)

    def petals(rx, ry):
        return b.merge(*(rotate(oval(50, 29, rx, ry), a) for a in range(0, 360, 60)))

    flower = petals(15, 23)
    g["❀"] = cut(flower, petals(5, 11), oval(50, 50, 5))
    g["✿"] = cut(flower, oval(50, 50, 10))
    g["●"] = oval(50, 50, 45)
    g["○"] = cut(g["●"], oval(50, 50, 31))
    arrow = b.line("M11 50H89M57 18L89 50L57 82", 16)
    for i, c in enumerate("→↓←↑"):
        g[c] = rotate(arrow, 90 * i)
    g["∞"] = b.line(
        "M50 50C25 -9 -12 69 25 70C50 70 52 30 75 30C112 30 75 109 50 50Z", 13
    )
    g["♪"] = b.merge(oval(36, 75, 19, 14), b.line("M48 75V16Q54 33 78 36", 14))
    g["♫"] = b.merge(
        oval(29, 75, 17, 13),
        oval(70, 66, 17, 13),
        b.line("M40 74V25L81 15V65M40 34L81 24", 12),
    )
    g["•"] = oval(50, 50, 18)

    smile = cut(
        oval(50, 48, 44),
        oval(36, 37, 5, 10),
        oval(64, 37, 5, 10),
        b.line("M25 55C34 80 66 80 75 55", 7),
    )
    acid = cut(
        b.draw("M7 43C7 -6 87 -12 93 38C102 85 73 76 59 89C46 101 -1 87 7 43Z"),
        b.line("M22 29L38 43M38 27L23 44", 6),
        b.line("M56 41C45 21 80 11 82 32C83 47 63 48 64 36Q65 30 71 33", 5),
        b.draw("M21 55Q52 73 82 49C73 75 39 97 21 55Z"),
    )
    drop = (
        "M50 6C57 6 57 16 75 41C101 78 71 95 50 95C29 95 -1 78 25 41C43 16 43 6 50 6Z"
    )
    # The two acid hearts share a tilted outline. The taller lobe folds
    # inward in a spiral, while the low side sags into the long stream.
    acid_body = b.draw(
        "M43 27C52 1 81 -4 94 15C103 28 98 46 86 55"
        "C78 61 84 70 74 73C65 75 65 67 59 78"
        "C54 88 52 100 39 95C29 91 36 77 24 73"
        "C12 69 20 60 12 53C-6 39 1 12 21 13C32 13 37 21 43 27Z"
    )
    acid_solid = cut(
        acid_body,
        b.line("M14 39Q11 27 24 25", 6),
        b.line("M46 74C48 53 85 56 85 30C85 8 54 14 58 32C60 41 73 39 72 30", 6),
    )
    acid_hollow = cut(
        acid_body,
        b.draw(
            "M41 75C37 58 14 54 15 36C16 22 31 27 34 40"
            "C37 54 46 51 49 40C53 25 63 13 76 17"
            "C91 22 87 43 74 47C65 50 58 43 61 35"
            "C63 30 70 31 72 36C75 29 67 23 60 28"
            "C51 35 60 50 56 57C53 63 48 67 46 75Q43 82 41 75Z"
        ),
    )
    # A low pool with two long jets on the impact diagonal and shorter,
    # heavier lobes on the trailing side.
    splash = b.draw(
        "M34 34C40 30 31 19 20 14C6 7 19 -5 26 4"
        "C33 15 40 31 46 29C54 27 44 15 53 15"
        "C60 15 52 29 60 30C68 31 84 14 88 7"
        "C95 -7 113 8 99 14C85 20 65 34 73 40"
        "C78 45 88 34 91 41C95 50 78 42 79 52"
        "C80 60 93 57 103 55C119 51 119 69 105 68"
        "C92 67 78 58 74 65C69 73 91 76 84 85"
        "C78 93 70 80 65 78C55 74 64 96 52 95"
        "C44 94 51 79 41 78C32 77 15 105 6 93"
        "C-4 81 33 75 28 67C24 60 18 72 15 66"
        "C10 57 28 59 24 50C20 42 -7 52 -3 38"
        "C1 26 26 42 34 34Z"
    )
    crown = cut(
        solid(
            "M17 80L9 29Q9 24 14 29L33 48L47 15Q50 9 53 15L67 48L86 29Q91 24 91 29L83 80Z",
            9,
        ),
        oval(50, 59, 6, 8),
    )
    skull = cut(
        b.draw(
            "M26 74Q6 73 7 46C8 -10 92 -10 93 46Q94 73 74 74L73 83Q70 96 62 87"
            "L61 80Q60 76 57 80L56 88Q50 100 44 88L43 80Q40 76 39 80L38 86Q30 96 27 85Z"
        ),
        oval(31, 46, 13, 14),
        oval(69, 46, 13, 14),
        b.draw("M50 58L44 69L56 69Z"),
    )
    ray = b.draw("M39 25Q46 22 45 13C44 1 59 1 56 13Q53 21 62 25Z")
    sun = b.merge(oval(50, 50, 30), *(rotate(ray, a) for a in range(0, 360, 36)))
    peace = b.merge(
        cut(oval(50, 50, 46), oval(50, 50, 34)),
        b.line("M50 10V90M19 74L50 46L81 74", 12),
    )
    bodies = [
        smile,
        acid,
        acid_solid,
        acid_hollow,
        g["★"],
        b.draw(drop),
        b.move(b.line(drop, 13), 6, 6, 0.88),
        splash,
        crown,
        skull,
        sun,
        peace,
    ]
    g.update(zip(ORIGINALS[:-1], bodies, strict=True))
    # Trace the handle, heel and curved sole with the same round caps as the letters.
    g[IRON_DRIP] = b.line("M36 9H110L124 91H9Q19 43 63 43H115", 17)
    return {c: b.move(p, 0, 800, 8, -8) for c, p in g.items()}


# Horizontal attachment, reach below the edge and terminal radius, in grid units.
# The iron uses its native outline with a wider sole.
HEART = [(42, 30, 5.7), (74, 29, 4), (22, 15, 3.2)]
STREAMS = dict(
    zip(
        ORIGINALS,
        [
            [(32, 24, 5), (63, 13, 3.5)],
            [(54, 26, 6), (25, 18, 5), (75, 13, 3)],
            HEART,
            HEART,
            [(26, 20, 5), (65, 17, 4), (76, 9, 2.6)],
            [],
            [],
            [(52, 18, 4), (14, 10, 3), (80, 12, 3)],
            [(25, 24, 5), (71, 18, 4)],
            [(68, 21, 5), (19, 22, 3.5)],
            [(26, 34, 4), (50, 15, 5)],
            [(30, 20, 5), (65, 23, 4)],
            [(39, 29, 5), (103, 16, 3.5), (83, 10, 2.8)],
        ],
        strict=True,
    )
)


# Place shorter streams on the everyday symbols. Keep tips clear of counters
# and use the same gravity direction on all four rotations of the arrow.
STREAMS.update(
    {
        "♡": [(48, 18, 4), (73, 11, 3)],
        "♥": [(59, 22, 4.5), (30, 14, 3.5), (77, 10, 3)],
        "☆": [(74, 19, 4), (25, 12, 3)],
        "★": [(26, 16, 4), (66, 12, 3)],
        "✧": [(50, 16, 3.5), (25, 11, 3)],
        "✦": [(48, 20, 4), (72, 14, 3)],
        "❀": [(50, 16, 3.5), (22, 14, 3)],
        "✿": [(48, 20, 4), (76, 13, 3)],
        "○": [(37, 21, 4), (70, 13, 3)],
        "●": [(58, 17, 4.5), (24, 13, 3), (77, 9, 2.5)],
        "□": [(28, 20, 4.5), (72, 11, 3)],
        "■": [(71, 22, 4.5), (21, 13, 3), (51, 11, 3.5)],
        "△": [(59, 17, 4), (28, 10, 3)],
        "▲": [(33, 21, 4.5), (75, 15, 3.5)],
        "◇": [(50, 19, 4), (26, 12, 3)],
        "◆": [(44, 21, 4), (71, 15, 3)],
        "←": [(26, 21, 4), (72, 14, 3)],
        "↑": [(50, 18, 4), (19, 13, 3)],
        "→": [(74, 20, 4), (20, 11, 3)],
        "↓": [(50, 18, 4), (77, 12, 3)],
        "∞": [(24, 21, 4), (78, 14, 3)],
        "♪": [(33, 18, 4), (74, 11, 3)],
        "♫": [(25, 17, 4), (74, 22, 3.5)],
        "•": [(48, 12, 3), (59, 8, 2)],
    }
)


def sites(p, offset, profile):
    result = []
    for u, _, _ in profile:
        x = 8 * u + offset
        edge = next(y for y in range(-40, 800) if p.contains((x, y)))
        top = next(y for y in range(edge, 802) if not p.contains((x, y)))
        result.append((x, edge, edge + min(52, (top - edge) // 2)))
    return result


# Extra space for parallel walls and separators. Tuck pointed silhouettes in.
BEARINGS = {
    "□": 69,
    "■": 69,
    "•": 106,
    "◇": 39,
    "◆": 39,
    "✧": 43,
    "✦": 43,
    "↑": 46,
    "↓": 46,
    IRON_DRIP: 61,
}


def kern_pairs(capitals_a):
    hearts = "♡♥" + ORIGINALS[2:4]
    stars = "☆★" + ORIGINALS[4]
    # Logical order. Allow for the lowest ink of either contextual form.
    return [
        ("LŁ", hearts, -104),
        ("LŁ", stars, -74),
        ("LŁ", "✧✦", -113),
        (capitals_a, hearts, -62),
        (hearts, capitals_a, -62),
        (capitals_a, stars, -49),
        (stars, capitals_a, -49),
        ("VYÝ", stars, -38),
        ("T", "○●", -36),
        ("○●", "T", -36),
        ("T", "△▲", -124),
        ("△▲", "T", -124),
        ("VYÝ", "△▲", -74),
        ("△▲", "VYÝ", -74),
        ("TX", "◇◆", -52),
        ("◇◆", "TX", -52),
        ("♪", "♫", -55),
        ("ג", "♡♥", -38),
        ("♡♥", "ג", -38),
        ("ל", "☆★", -38),
    ]
