"""HTML companion for the PDF drawing functions in specimen.py."""

import hebrew
from html import escape
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen

root = Path(__file__).resolve().parent.parent
sections = []  # Each entry contains English and Hebrew markup pairs.
contents = []
sheets = [
    ("cover", "Overview"),
    ("drip", "Drip"),
    ("splatter", "Splatter"),
    ("weight", "Weight"),
    ("presets", "Presets"),
    ("characters", "Characters"),
    ("latin", "Extended Latin"),
    ("alternates", "Alternates"),
]


def start(i, bg):
    slug, title = sheets[i - 1]
    translated = hebrew.SECTIONS[title]
    contents.append((f'<a href="#{slug}">{title}</a>', f'<a href="#{slug}">{translated}</a>'))
    sections.append([])
    emit(f'<section id="{slug}" aria-label="{title}">',
         f'<section id="{slug}" aria-label="{translated}">')
    # The drawing coordinates stay LTR. Give each Hebrew run its own direction.
    emit(f'<svg direction="ltr" viewBox="0 0 650 930" style="background:{bg}" xmlns="http://www.w3.org/2000/svg">')


def emit(markup, translated=None):
    sections[-1].append((markup, translated if translated is not None else markup))


def label(x, y, s, color, size, right):
    def draw(value, position, end, direction):
        anchor = "end" if end else "start"
        return (
            f'<text x="{position}" y="{y}" direction="{direction}" font-size="{size}" '
            f'fill="{color}" text-anchor="{anchor}">{escape(value)}</text>'
        )

    translated = hebrew.caption(s)
    rtl = translated != s
    # The linked footer keeps its original coordinates in both languages.
    mirror = y != 907
    he_right = not right if mirror else right
    he_anchor_end = not he_right if rtl else he_right
    emit(
        draw(s, x, right, "ltr"),
        draw(translated, 650 - x if mirror else x, he_anchor_end, "rtl" if rtl else "ltr"),
    )


def line(x, y, end, color, width):
    emit(f'<path d="M{x} {y}H{end:g}" stroke="{color}" stroke-width="{width}"/>')


def track(x, y, width, fraction, color, base):
    # Match the direction of the sliders on each homepage.
    emit("<g>", '<g transform="translate(650 0) scale(-1 1)">')
    end = x + width * fraction
    line(x, y, x + width, base, 2.5)
    line(x, y, end, color, 2.5)
    emit(f'<circle cx="{end:g}" cy="{y}" r="4.6" fill="{color}"/>')
    emit("</g>")


def sample(s, x, y, scale, color, axes, on, gs, names, advance):
    drip, drop, weight = axes
    if names and (names[0].endswith(".drop") or s == "\u00ad"):
        # Browsers hide soft hyphens and cannot shape isolated alternates.
        label = "Soft hyphen" if s == "\u00ad" else f"{s} alternate"
        pen = SVGPathPen(gs, ntos=lambda v: f"{round(v,2):g}")
        gs[names[0]].draw(pen)
        localized = "מקף רך" if s == "\u00ad" else f"צורה חלופית של {s}"
        path = (
            f'<path role="img" aria-label="{escape(label)}" fill="{color}" transform="translate({x:g} {y}) scale({scale:g} -{scale:g})" d="{pen.getCommands()}"/>'
        )
        emit(path, path.replace(escape(label), escape(localized)))
        return
    rtl = any(1488 <= ord(ch) <= 1514 for ch in s)
    lang = 'lang="he" direction="rtl"' if rtl else 'lang="en"'
    if rtl:
        x += advance * scale
    style = f"font-variation-settings:'DRIP' {drip},'SPLT' {drop},'wght' {weight};font-feature-settings:'calt' {int(on)}"
    markup = (
        f'<text class="tip" {lang} x="{x:g}" y="{y}" font-size="{scale*1000:g}" fill="{color}" style="{style}">{escape(s)}</text>'
    )
    if s in hebrew.AXES:
        emit(markup, f'<text class="tip" lang="he" direction="rtl" x="620" y="{y}" font-size="{scale*1000:g}" fill="{color}" style="{style}">{hebrew.AXES[s]}</text>')
    else:
        emit(markup)


def link(y1, y2, axes=None):
    url = "index.html"
    localized = "לנסות את טיפ טיפה"
    title = "Try Tip Tipa"
    if axes:
        drip, drop, weight = axes
        url += f"?drip={drip}&amp;splatter={drop}&amp;weight={weight}"
        localized = f"לניסיון עם טפטוף {drip}, התזה {drop}, משקל {weight}"
        title = f"Try Drip {drip}, Splatter {drop}, Weight {weight}"
    width = 582 if axes else 238
    rect = f'<rect x="34" y="{y1}" width="{width}" height="{y2-y1}" rx="4"/>'
    he_url = url.replace("index.html", "index-he.html")
    emit(f'<a href="{url}" aria-label="{title}">{rect}</a>',
         f'<a href="{he_url}" aria-label="{localized}">{rect}</a>')


def save():
    assert len(sections) == len(sheets)
    template = (root / "src/specimen.html").read_text()
    home = (root / "src/index.html").read_text()
    for lang, suffix in enumerate(("", "-he")):
        layout = hebrew.specimen(template) if lang else template
        nav = "\n".join(item[lang] for item in contents)
        pages = "\n".join(
            "\n".join(item[lang] for item in sheet) + "\n</svg></section>"
            for sheet in sections
        )
        (root / f"docs/specimen{suffix}.html").write_text(
            layout.replace("<!-- contents -->", nav).replace("<!-- sheets -->", pages)
        )
        (root / f"docs/index{suffix}.html").write_text(hebrew.home(home) if lang else home)
