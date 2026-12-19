"""Build Tip Tipa’s three static CFF styles from the original stroke drawings."""

import json, subprocess, unicodedata as ud, sys
from pathlib import Path
from xml.etree import ElementTree as ET
import pathops as sk
from fontTools.svgLib.path import parse_path
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.agl import UV2AGL
from fontTools.ttLib import TTFont

SRC = Path(__file__).resolve().parent
OUT = SRC.parent
FAMILY = sys.argv[1] if len(sys.argv) > 1 else "Tip Tipa"
AUTHOR = "Tom Bigelajzen"
COPY = "Copyright 2026 " + AUTHOR
IRON = 0xF8E0


def draw(d, w=0):
    p = sk.Path()
    parse_path(d, p.getPen())
    if w:
        p.stroke(w, 1, 1, 4)
        p.convertConicsToQuads()
        p.simplify(clockwise=True)
    return p


def merge(*items):
    p = sk.Path()
    for q in items:
        p = sk.op(p, q, sk.PathOp.UNION, clockwise=True)
    return p


def move(p, x=0, y=0, s=1, t=None):
    return p.transform(s, 0, 0, s if t is None else t, x, y)


def fit(p, left=50):
    return move(p, left - p.bounds[0])


def dot(x, y, r=76):
    return draw(f"M{x} {y}v1", r * 2)


def line(d, w=125):
    return draw(d, w)


def symbols(g, style, anchors=None):
    # Each row uses a shared cap-height grid. Stroke caps and joins are rounded.
    specs = {
        "`": (135, "M0 753L154 595"),
        "!": (156, "M0 703V360"),
        '"': (102, "M0 752V559 M202 752V559"),
        "#": (100, "M169 740L53 70 M440 740L324 70 M0 292H480 M35 518H515"),
        "$": (
            110,
            "M430 650C73 865 -135 433 232 400C611 366 395 -55 30 146 M230 104V-35 M230 700V825",
        ),
        "%": (
            105,
            "M66 46L529 746 M122 753C-41 753 -41 473 122 473C285 473 285 753 122 753Z M472 330C309 330 309 50 472 50C635 50 635 330 472 330Z",
        ),
        "&": (
            122,
            "M565 51L147 485C-64 741 371 861 371 631C371 433 0 443 0 224C0 -44 424 -3 543 393",
        ),
        "'": (107, "M0 746V565"),
        "(": (125, "M200 827Q-165 390 200 -83"),
        ")": (125, "M0 827Q365 390 0 -83"),
        "*": (100, "M191 750V354 M0 651L382 453 M0 453L382 651"),
        "+": (125, "M0 328H480 M240 88V568"),
        ",": (130, "M100 90Q116 -33 0 -135"),
        "-": (118, "M0 317H290"),
        "/": (115, "M0 -30L401 803"),
        "<": (119, "M407 567L0 327L407 87"),
        "=": (106, "M0 455H463 M0 202H463"),
        ">": (119, "M0 567L407 327L0 87"),
        "?": (135, "M0 607C40 811 435 773 425 574C425 420 220 458 220 348"),
        "@": (
            130,
            "M571 545V290C571 140 799 171 799 422C799 951 0 938 0 390C0 34 315 -80 547 15 M571 390C571 614 224 611 224 390C224 151 571 165 571 390Z",
        ),
        "[": (110, "M174 803H0V-68H174"),
        "]": (110, "M0 803H174V-68H0"),
        "\\": (115, "M0 803L401 -30"),
        "^": (110, "M0 434L210 749L420 434"),
        "_": (98, "M0 -198H495"),
        "|": (101, "M0 812V-136"),
        "{": (108, "M260 819C4 819 260 365 0 365C260 365 4 -92 260 -92"),
        "}": (108, "M0 819C256 819 0 365 260 365C0 365 256 -92 0 -92"),
        "~": (103, "M0 302C149 525 299 156 448 379"),
        "£": (
            113,
            "M460 655C377 800 103 741 142 511C178 316 190 214 0 61H491 M17 365H354",
        ),
        "¤": (
            97,
            "M0 595L84 511 M319 511L403 595 M0 102L84 186 M319 186L403 102 M201 538C-50 538 -50 160 201 160C452 160 452 538 201 538Z",
        ),
        "¥": (100, "M0 745L243 413L486 745 M243 413V53 M34 371H452 M34 193H452"),
        "¦": (104, "M0 812V463 M0 211V-136"),
        "§": (
            98,
            "M332 694C183 815 -36 668 83 542C167 456 514 407 318 198 M88 553C-108 343 244 295 324 208C442 83 223 -65 74 56",
        ),
        "«": (100, "M158 513L0 321L158 129 M399 513L241 321L399 129"),
        "»": (100, "M0 513L158 321L0 129 M241 513L399 321L241 129"),
        "¬": (105, "M0 426H459V207"),
        "°": (72, "M122 758C-40 758 -40 511 122 511C284 511 284 758 122 758Z"),
        "±": (105, "M0 410H480 M240 207V613 M0 49H480"),
        "µ": (130, "M0 533V-180 M0 278C0 2 367 2 367 278V533 M367 324V65"),
        "¶": (
            100,
            "M265 732V-99 M466 732V-99 M500 732H200C-55 732 -55 327 200 327H256 M153 662V394",
        ),
        "×": (121, "M0 139L408 547 M0 547L408 139"),
        "€": (112, "M570 680C-30 1010 -30 -205 570 120 M0 510H415 M0 285H375"),
        "–": (102, "M0 317H520"),
        "—": (102, "M0 317H887"),
        "‘": (104, "M78 778Q-18 682 0 572"),
        "’": (104, "M78 778Q96 668 0 572"),
        "‹": (100, "M158 513L0 321L158 129"),
        "›": (100, "M0 513L158 321L0 129"),
        "₪": (
            140,
            "M0 68V638H300Q444 638 444 494V284 M222 422V68H515Q666 68 666 219V638",
        ),
    }
    specs["¢"] = (135, "M461 599C-76 855 -76 -60 461 177 M278 658V800 M278 123V-24")
    # Each jet starts inside the underlying stroke. Endpoints are the bottom
    # of the bulb, not its centre. Keep the interior of every counter clear.
    jets = {
        "!": [(0, 90, -137)],
        "?": [(220, 90, -133)],
        '"': [(0, 559, 367), (202, 559, 421)],
        "'": [(0, 565, 348)],
        "`": [(154, 595, 421)],
        "#": [(53, 70, -143), (324, 70, -68), (203, 292, 149)],
        "$": [(230, -30, -199), (64, 132, -40), (397, 171, -79)],
        "%": [(472, 50, -119), (66, 46, -183), (76, 488, 336)],
        "&": [(181, 59, -144), (565, 51, -80), (38, 146, -52)],
        "(": [(200, -83, -260), (58, 151, -71)],
        ")": [(0, -83, -260), (142, 151, -71)],
        "*": [(191, 354, 188), (382, 453, 316), (0, 453, 272)],
        "+": [(240, 88, -118), (0, 328, 163), (480, 328, 193)],
        ",": [(0, -135, -283)],
        "-": [(79, 317, 108), (270, 317, 183)],
        ".": [(0, 90, -125)],
        "/": [(0, -30, -234), (145, 267, 12)],
        ":": [(0, 90, -112), (0, 477, 330)],
        ";": [(0, -135, -283), (68, 468, 310)],
        "<": [(407, 87, -125), (0, 327, 115)],
        ">": [(0, 87, -125), (407, 327, 115)],
        "=": [(348, 202, -4), (34, 202, 72), (169, 202, 37)],
        "@": [(260, 21, -169), (497, 0, -150), (89, 126, -86)],
        "[": [(25, -68, -264), (173, -68, -197)],
        "]": [(149, -68, -264), (1, -68, -197)],
        "\u005c": [(401, -30, -234), (256, 267, 12)],
        "^": [(0, 434, 219), (420, 434, 300)],
        "_": [(352, -198, -383), (37, -198, -343), (202, -198, -299)],
        "{": [(254, -92, -276), (0, 365, 184)],
        "}": [(6, -92, -276), (260, 365, 184)],
        "|": [(0, -136, -335)],
        "~": [(82, 368, 176), (341, 316, 164)],
        "¢": [(278, -24, -179), (435, 166, -32), (95, 217, -53)],
        "£": [(141, 61, -157), (463, 61, -91), (281, 61, -44)],
        "¤": [(0, 102, -70), (403, 102, -118), (201, 160, 9)],
        "¥": [(243, 53, -163), (34, 193, 28), (452, 193, -15)],
        "₪": [(0, 68, -156), (455, 68, -97), (236, 68, -168)],
        "€": [(343, 70, -139), (541, 105, -60), (188, 168, -49)],
    }
    wild = style == "Wild"
    melt = style == "Melt"

    def finish(c, body):
        for i, (x, y, end) in enumerate(jets[c]):
            if i and not wild:
                continue
            length = y - end
            if melt:
                length = max(107, length - 40)
            if wild and not i:
                length += 35
            # Rounded shoulder and a heavier bulb for Wild.
            neck = 34 if melt else 40
            bulb = 49 if wild else neck
            jet = draw(
                f"M-66 0H66 C66 -58 {neck} -56 {neck} -93 "
                f"L{bulb} -145 C{bulb} -218 -{bulb} -218 -{bulb} -145 "
                f"L-{neck} -93 C-{neck} -56 -66 -58 -66 0Z"
            )
            body = merge(body, move(jet, x, y, 0.87 if i else 1, length / 200))
        return body

    for c, (w, d) in specs.items():
        if c in jets:
            w = min(194, w + (20 if c in "@#%&₪¤" else 44))
        g[c] = line(d, w)
    for c, x in [("!", 0), ("?", 220)]:
        g[c] = merge(g[c], dot(x, 93, 94))
    g["."] = dot(0, 93, 94)
    g[":"] = merge(g["."], dot(0, 477, 94))
    g[";"] = merge(g[","], dot(68, 468, 94))
    if anchors is not None:
        anchors.update(jets)
    else:
        for c in jets:
            g[c] = finish(c, g[c])
    for c, b in [("¡", "!"), ("¿", "?")]:
        g[c] = move(g[b], 0, 610, -1)
    g["·"] = dot(0, 332)
    g["…"] = merge(*[dot(x, 69, 69) for x in (0, 222, 444)])
    g["÷"] = merge(line("M0 336H462", 108), dot(231, 553, 64), dot(231, 119, 64))

    for c, b in [("“", "‘"), ("”", "’")]:
        g[c] = merge(g[b], move(g[b], 198))
    for c, b in [("©", "C"), ("®", "R")]:
        g[c] = merge(
            line("M370 760C-118 760 -118 28 370 28C858 28 858 760 370 760Z", 75),
            move(g[b], 179, 203, 0.51),
        )
    g["ª"] = move(g["a"], 0, 474, 0.55)
    g["º"] = move(g["o"], 0, 474, 0.55)
    for i, c in enumerate("¹²³", 1):
        g[c] = move(g[str(i)], 0, 437, 0.45)
    for c, a, b in [("¼", "1", "4"), ("½", "1", "2"), ("¾", "3", "4")]:
        g[c] = merge(
            move(g[a], 0, 458, 0.42),
            line("M180 22L637 753", 71),
            move(g[b], 542, 59, 0.42),
        )
    g["\xad"] = g["-"]
    g["−"] = g["–"]


def extend(g):
    # Marks are placed relative to the actual ink, including ascenders and drips.
    marks = {
        "̀": line("M-82 114L62 0", 85),
        "́": line("M-62 0L82 114", 85),
        "̂": line("M-128 0L0 102L128 0", 79),
        "̌": line("M-128 102L0 0L128 102", 79),
        "̃": line("M-148 10C-47 156 47 -65 148 80", 76),
        "̄": line("M-123 0H123", 80),
        "̆": line("M-123 88Q0 -94 123 88", 78),
        "̇": dot(0, 0, 62),
        "̈": merge(dot(-100, 0, 57), dot(100, 0, 57)),
        "̊": line("M0 170C-114 170 -114 0 0 0C114 0 114 170 0 170Z", 61),
        "̋": line("M-142 0L-64 125M39 0L117 125", 74),
        "̧": line("M0 0L-38 -68C108 -48 93 -178 -47 -165", 67),
        "̨": line("M0 0Q-133 -173 44 -130", 71),
    }
    for a, b in zip("´ˆˇ˜¯˘˙¨˚˝¸˛", "̧̨́̂̌̃̄̆̇̈̊̋"):
        g[a] = move(marks[b], 0, 0 if b in "̧̨" else 626)
    g["ı"] = min(g["i"].contours, key=lambda p: p.bounds[1])
    g["ſ"] = merge(line("M150 0V564Q150 752 315 739", 160), line("M44 475H151", 125))
    for a, b in [("Æ", "AE"), ("æ", "ae"), ("Œ", "OE"), ("œ", "oe")]:
        left = move(g[b[0]], 0, 0, 0.79, 1)
        right = move(g[b[1]], 0, 0, 0.76, 1)
        g[a] = merge(left, fit(right, left.bounds[2] - 85))
    for a, b in [("Ĳ", "IJ"), ("ĳ", "ij")]:
        g[a] = merge(g[b[0]], fit(g[b[1]], g[b[0]].bounds[2] + 60))
    for a, b in [
        ("Ð", "D"),
        ("Đ", "D"),
        ("đ", "d"),
        ("Ħ", "H"),
        ("ħ", "h"),
        ("Ŧ", "T"),
        ("ŧ", "t"),
    ]:
        x = 508 if a == "đ" else 133 if a in "ħĐÐ" else 389 if a == "Ŧ" else 244
        y = 671 if a in "đħ" else 592 if a == "Ħ" else 354 if a != "ŧ" else 238
        g[a] = merge(g[b], line(f"M{x-241} {y}h482", 81))
    for a, b in [("Ø", "O"), ("ø", "o"), ("Ł", "L"), ("ł", "l")]:
        g[a] = merge(
            g[b],
            line(
                {
                    "Ø": "M66 2L732 791",
                    "ø": "M48 10L624 600",
                    "Ł": "M-25 269L424 542",
                    "ł": "M-24 277L332 492",
                }[a],
                94,
            ),
        )
    for a, b in [("Þ", "P"), ("þ", "p")]:
        g[a] = merge(
            move(g[b], 0, 0, 1, 0.78) if a == "Þ" else g[b], line("M149 143V721", 163)
        )
    g["ß"] = line(
        "M80 -84V516C80 811 478 766 438 553C407 409 235 423 337 352C621 222 456 4 279 93",
        156,
    )
    g["ð"] = merge(
        g["o"], line("M147 805Q492 696 540 324", 149), line("M110 562L456 798", 73)
    )
    g["ĸ"] = line("M80 -40V515 M450 510L80 204 M249 341L463 70", 160)
    g["Ŀ"] = merge(g["L"], dot(491, 448, 78))
    g["ŀ"] = merge(g["l"], dot(386, 415, 65))
    g["ŉ"] = merge(move(g["n"], 176), g["’"])
    for a, b in [("Ŋ", "N"), ("ŋ", "n")]:
        x = 629 if a == "Ŋ" else 539
        g[a] = merge(g[b], line(f"M{x} 163V16q0 -201 -173 -201", 157))
    # Keep comma accents compact regardless of the punctuation's drip length.
    comma = move(line("M93 92Q105 -4 0 -100", 130), 0, 0, 0.7)
    for c in map(chr, range(0xC0, 0x180)):
        if c in g:
            continue
        base, accent = ud.normalize("NFD", c)
        p = g["ı" if base == "i" else base]
        if base == "j":
            p = min(p.contours, key=lambda q: q.bounds[1])
        l, b, r, t = p.bounds
        mark = marks[accent]
        cx = (l + r) / 2
        if c in "ďľťĽ":
            mark = fit(comma, r + 34)
            mark = move(mark, 0, 810 - mark.bounds[3])
        elif c == "ģ":
            mark = move(comma, cx + 35, t + 127, -1)
        elif c in "ĢĶķĻļŅņŖŗ":
            mark = move(comma, cx - 38, b - 145)
        elif accent in "̧̨":
            cx = min(p.points, key=lambda pt: pt[1])[0]
            if accent == "̨":
                # Curl down from the right-hand stem instead of crossing the central drip.
                cx = max((x for x, y in p.points if y < 65), default=cx) - 48
                b = min((y for x, y in p.points if abs(x - cx) < 36), default=b)
            mark = move(mark, cx, b + 21)
        else:
            mark = move(mark, cx, t + 45 - mark.bounds[1])
        g[c] = merge(p, mark)
    # Romanian comma-below forms are also useful alongside the legacy cedilla forms.
    for c in "ȘșȚț":
        base = ud.normalize("NFD", c)[0]
        p = g[base]
        l, b, r, t = p.bounds
        g[c] = merge(p, move(comma, (l + r) / 2 - 35, b - 165))
    g[chr(IRON)] = move(
        draw(ET.parse(SRC / "iron.svg").find("{*}path").get("d")),
        0,
        800,
        800 / 90.65,
        -800 / 90.65,
    )


def features(
    f, cm, alts, style, sparse=None, symbols="", symbol_kerns=None, hebrew_scale=1
):
    def names(chars):
        return " ".join(cm[ord(c)] for c in chars)

    plain = [n for c, n in cm.items() if chr(c).isalnum()]
    gap = {"Regular": 4, "Melt": 3, "Wild": 2}[style]
    ignore = ", ".join("@drops " + ("@plain " * i) + "@selected'" for i in range(gap))
    selected = sparse or alts

    def alternates(chars):
        return " ".join(cm[ord(c)] + ".drop" for c in chars)

    fea = f"""languagesystem DFLT dflt;
 languagesystem latn dflt;
 languagesystem hebr dflt;
 @plain = [{' '.join(plain)}];
 @selected = [{names(selected)}];
 @drops = [{alternates(selected)}];
 """
    if sparse:
        fea += f"@more = [{names(alts)}]; @allDrops = [{alternates(alts)}];"
    fea += f"""
 feature calt {{
 """
    if symbols:
        # An isolated symbol can shed drops. Break up strings of ornaments.
        fea += f"""
        lookup Symbols {{
          @symbols = [{names(symbols)}];
          @wet = [{alternates(symbols)}];
          ignore sub @wet @symbols';
          sub @symbols' by @wet;
        }} Symbols;
        """
    fea += f"""
 lookup Sparse {{
 ignore sub {ignore};
 sub @plain @selected' @plain {'@plain' if style!='Wild' else ''} by @drops;
 }} Sparse;
 """
    if sparse:
        # Run Wild's original lookup before filling gaps at higher densities.
        fea += """
        lookup Medium {
          sub @drops @plain @more' by @allDrops;
          sub @more' @plain @drops by @allDrops;
          sub @plain @more' @plain by @allDrops;
        } Medium;
        lookup Dense {
          sub @more' @allDrops by @allDrops;
          sub @more' @plain by @allDrops;
        } Dense;
        """
    fea += "} calt;\n"

    # Include contextual alternates in kerning classes.
    def kernclass(chars):
        return (
            "["
            + " ".join(
                cm[ord(c)] + (" " + cm[ord(c)] + ".drop" if c in alts or c in symbols else "")
                for c in chars
            )
            + "]"
        )

    fea += "feature kern {\n"
    # Logical reading order for both scripts. Wild's extra drips occupy
    # some of the white space below the r and the capital overhangs.
    wild = style == "Wild"
    capitals_a = "AÀÁÂÃÄÅĀĂĄ"
    rounds = "acdegoqàáâãäåāăąçćĉċčèéêëēĕėęěĝğġģòóôõöøōŏő"
    pairs = [
        (capitals_a, "TVYÝ", -124 if wild else -145),
        (capitals_a, "W", -100),
        ("VYÝ", capitals_a, -120 if wild else -145),
        ("W", capitals_a, -96),
        ("LŁ", "TVYÝ", -140 if wild else -169),
        ("LŁ", "W", -105),
        ("T", "aoecgqs", -98 if wild else -136),
        ("T", "mnpruvwxyz", -65 if wild else -84),
        ("T", capitals_a, -117 if wild else -145),
        ("V", "aoecgqs", -78),
        ("YÝ", "aoecgqs", -105),
        ("W", "aoecgqs", -57),
        ("VYWÝ", "u", -37),
        ("P", capitals_a, -84),
        ("FA", ".,", -33),
        ("rŕřŗ", rounds, -60 if wild else -76),
        ("rŕřŗ", "sśŝşšș", -41),
        ("rŕřŗ", "mnpuvwxyz", -20 if wild else -28),
        ("vz", rounds, -46),
        ("z", "yv", -29),
        ("p", "sśŝşšș", -24),
        ("CÇ", "r", -16),
        ("וי", "ל", -14),
        ("ו", "ג", -87 if wild else -94),
        ("ידזרל", "ג", -100),
        ("טסש", "ג", -39),
        ("ג", "דזטכלסעקש", -60 if wild else -70),
        ("ג", "י", -75),
        ("ג", "פצ", -41),
        ("ג", "אבגהוחמנת", -18),
        ("וי", "פמסר", -44),
        ("וי", "כ", -55),
        ("וי", "ב", -80),
    ]
    if symbol_kerns:
        pairs.extend(symbol_kerns(capitals_a))
    for a, b, v in pairs:
        # The first logical Hebrew glyph is on the right. Move its ink
        # with its advance, so the adjustment lands inside the pair.
        rtl = any(ud.bidirectional(c) == "R" for c in (a[0], b[0]))
        if rtl:
            v = round(v * hebrew_scale)
        value = f"<{v} 0 {v} 0>" if rtl else str(v)
        fea += f"pos {kernclass(a)} {kernclass(b)} {value};\n"
    fea += "} kern;"
    addOpenTypeFeaturesFromString(f, fea)


def build(style):
    data = json.loads(subprocess.check_output(["node", SRC / "outlines.cjs", style]))
    g = {c: draw(d) for c, (d, _) in data.items()}
    symbols(g, style)
    extend(g)
    g[" "] = sk.Path()
    g["\xa0"] = sk.Path()
    assert not set(
        map(chr, [*range(32, 127), *range(160, 384), *range(1488, 1515)])
    ) - set(g)
    cm = {ord(c): UV2AGL.get(ord(c), f"uni{ord(c):04X}") for c in sorted(g)}
    paths = {".notdef": line("M50 45H495V730H50Z M50 45L495 730", 81)}
    advance = {".notdef": 556}
    for c, p in g.items():
        n = cm[ord(c)]
        if c in " \xa0":
            paths[n] = p
            advance[n] = 350
            continue
        p = fit(p, 53)
        paths[n] = p
        advance[n] = round(p.bounds[2]) + 53
    for chars in ["0123456789+−÷×=<>±¬"]:
        width = max(advance[cm[ord(c)]] for c in chars)
        for c in chars:
            n = cm[ord(c)]
            paths[n] = move(paths[n], (width - advance[n]) / 2)
            advance[n] = width
    alts = "CEHLMOPRSTWacehmnorsw0247אטכמפשרת"
    for c in alts:
        n = cm[ord(c)]
        p = paths[n]
        x, y = min(p.points, key=lambda pt: pt[1])
        drop = draw(
            "M0 0C-8 -14 -43 -50 -43 -77C-43 -134 43 -134 43 -77C43 -50 8 -14 0 0Z"
        )
        q = sk.Path()
        q.addPath(p)
        q.addPath(move(drop, x, y - 55))
        paths[n + ".drop"] = q
        advance[n + ".drop"] = advance[n]
    metrics = {}
    strings = {}
    for n, p in paths.items():
        pen = T2CharStringPen(advance[n], None)
        p.draw(pen)
        strings[n] = pen.getCharString()
        metrics[n] = (advance[n], round(p.bounds[0]) if len(p) else 0)
    fb = FontBuilder(1000, isTTF=False)
    fb.font["head"].fontRevision = 1.002
    fb.setupGlyphOrder(list(paths))
    fb.setupCharacterMap(cm)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1120, descent=-640, lineGap=0)
    full = FAMILY + " " + style
    ps = FAMILY.replace(" ", "") + "-" + style
    legacy = FAMILY if style == "Regular" else full
    heb = "טיפ טיפה"
    fb.setupNameTable(
        {
            "copyright": COPY,
            "familyName": legacy,
            "styleName": "Regular",
            "uniqueFontIdentifier": "1.002;TBIG;" + ps,
            "fullName": full,
            "psName": ps,
            "version": "Version 1.002",
            "designer": AUTHOR,
            "manufacturer": AUTHOR,
            "designerURL": "https://tombigel.com/",
            "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org",
            "licenseInfoURL": "https://openfontlicense.org",
            "typographicFamily": {"en": FAMILY, "he": heb},
            "typographicSubfamily": style,
        },
        mac=False,
    )
    fb.setupOS2(
        version=4,
        sTypoAscender=1120,
        sTypoDescender=-640,
        sTypoLineGap=0,
        usWinAscent=1120,
        usWinDescent=640,
        sCapHeight=round(g["H"].bounds[3]),
        sxHeight=round(g["x"].bounds[3]),
        usWeightClass=400,
        fsSelection=192,
        achVendID="TBIG",
        yStrikeoutPosition=320,
        yStrikeoutSize=72,
    )
    fb.font["OS/2"].recalcCodePageRanges(fb.font)
    fb.setupPost(underlinePosition=-295, underlineThickness=68)
    fb.setupCFF(
        ps,
        dict(
            FullName=full,
            FamilyName=FAMILY,
            Weight="Regular",
            version="1.002",
            Notice=COPY,
        ),
        strings,
        dict(
            BlueValues=[-9, 0, 610, 620, 799, 811, 839, 849],
            StdHW=180,
            StdVW=200,
            StemSnapH=[95, 125, 180, 200],
            StemSnapV=[95, 125, 180, 200],
        ),
    )
    features(fb.font, cm, alts, style)
    fb.setupMaxp()
    path = OUT / (ps + ".otf")
    fb.save(path)
    subprocess.run(
        [Path(sys.executable).with_name("otfautohint"), "-p", "1", "--no-flex", path],
        check=True,
    )
    print(path, len(cm), len(paths), flush=True)


if __name__ == "__main__":
    for style in ["Regular", "Melt", "Wild"]:
        build(style)
