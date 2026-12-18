"""HTML companion for the PDF drawing functions in specimen.py."""

from html import escape
from pathlib import Path
from fontTools.pens.svgPathPen import SVGPathPen

root = Path(__file__).resolve().parent.parent
sections = []
contents = []
sheets = [
    ("cover", "Overview"),
    ("wildness", "Wildness"),
    ("drops", "Drops"),
    ("weight", "Weight"),
    ("presets", "Presets"),
    ("characters", "Characters"),
    ("latin", "Extended Latin"),
    ("alternates", "Alternates"),
]


def start(i, bg):
    slug, title = sheets[i - 1]
    contents.append(f'<a href="#{slug}">{title}</a>')
    sections.append(
        [
            f'<section id="{slug}" aria-label="{title}">',
            f'<svg viewBox="0 0 650 930" style="background:{bg}" xmlns="http://www.w3.org/2000/svg">',
        ]
    )


def emit(markup):
    sections[-1].append(markup)


def label(x, y, s, color, size, right):
    anchor = "end" if right else "start"
    emit(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(s)}</text>'
    )


def line(x, y, end, color, width):
    emit(f'<path d="M{x} {y}H{end:g}" stroke="{color}" stroke-width="{width}"/>')


def track(x, y, width, fraction, color, base):
    end = x + width * fraction
    line(x, y, x + width, base, 2.5)
    line(x, y, end, color, 2.5)
    emit(f'<circle cx="{end:g}" cy="{y}" r="4.6" fill="{color}"/>')


def sample(s, x, y, scale, color, axes, on, gs, names, advance):
    wild, drop, weight = axes
    if names and (names[0].endswith(".drop") or s == "\u00ad"):
        # Browsers hide soft hyphens and cannot shape isolated alternates.
        label = "Soft hyphen" if s == "\u00ad" else f"{s} alternate"
        pen = SVGPathPen(gs, ntos=lambda v: f"{round(v,2):g}")
        gs[names[0]].draw(pen)
        emit(
            f'<path role="img" aria-label="{escape(label)}" fill="{color}" transform="translate({x:g} {y}) scale({scale:g} -{scale:g})" d="{pen.getCommands()}"/>'
        )
        return
    rtl = any(1488 <= ord(ch) <= 1514 for ch in s)
    lang = 'lang="he" direction="rtl"' if rtl else 'lang="en"'
    if rtl:
        x += advance * scale
    style = f"font-variation-settings:'WILD' {wild},'DROP' {drop},'wght' {weight};font-feature-settings:'calt' {int(on)}"
    emit(
        f'<text class="tip" {lang} x="{x:g}" y="{y}" font-size="{scale*1000:g}" fill="{color}" style="{style}">{escape(s)}</text>'
    )


def link(y1, y2, axes=None):
    url = "./"
    title = "Try Tip Tipa"
    if axes:
        wild, drop, weight = axes
        url += f"?wild={wild}&amp;drop={drop}&amp;weight={weight}"
        title = f"Try Wildness {wild}, Drops {drop}, Weight {weight}"
    width = 582 if axes else 238
    emit(
        f'<a href="{url}" aria-label="{title}"><rect x="34" y="{y1}" width="{width}" height="{y2-y1}" rx="4"/></a>'
    )


def save():
    assert len(sections) == len(sheets)
    template = (root / "src/specimen.html").read_text()
    pages = "\n".join("\n".join(sheet) + "\n</svg></section>" for sheet in sections)
    (root / "docs/specimen.html").write_text(
        template.replace("<!-- contents -->", "\n".join(contents)).replace(
            "<!-- sheets -->", pages
        )
    )
