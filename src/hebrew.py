"""Hebrew UI copy and layout for the two static web pages."""

import json
import re

DESIGNER = "תום ביגלאייזן"
CREDIT = f"גופן של {DESIGNER}, שנוצר עם AI וקצת אובססיה לפרטים הקטנים."
AXES = {"Drip": "טפטוף", "Splatter": "התזה", "Weight": "משקל"}
PRESETS = {
    "Gentle": "עדין", "Melt": "נמס", "Regular": "רגיל",
    "Wild": "מבולגן", "Splash": "שפריץ", "Bold": "שמן",
}
SECTIONS = {
    "Overview": "סקירה", **AXES, "Presets": "סגנונות",
    "Characters": "תווים", "Extended Latin": "לטינית מורחבת",
    "Alternates": "צורות חלופיות",
}
SYMBOLS = [
    "לב חלול", "לב", "כוכב חלול", "כוכב", "ניצוץ חלול", "ניצוץ", "פרח חלול", "פרח",
    "עיגול חלול", "עיגול", "ריבוע חלול", "ריבוע", "משולש חלול", "משולש", "מעוין חלול", "מעוין",
    "חץ שמאלה", "חץ למעלה", "חץ ימינה", "חץ למטה", "אינסוף", "תו שמינית", "שתי שמיניות", "תבליט",
    "אמפרסנד", "חיוך מטפטף", "סמיילי אסיד", "לב אסיד", "לב אסיד חלול", "כוכב נמס",
    "טיפה", "טיפה חלולה", "כתם צבע", "כתר נוזלי", "גולגולת מטפטפת", "שמש נוזלית", "סמל שלום נמס", "מגהץ מטפטף",
]


def translate(html, pairs):
    for source, target in pairs.items():
        if source not in html:
            raise ValueError(f"Missing source for Hebrew translation: {source}")
        html = html.replace(source, target)
    return html


def template(html, page):
    return translate(html, {
        '<html lang="en">': '<html lang="he" dir="rtl">',
        f'hreflang="he" href="{page}-he.html"': f'hreflang="en" href="{page}.html"',
        'lang="he" hreflang="en"': 'lang="en" hreflang="en"',
        '>עברית</a>': '>English</a>',
        'Download TTF + WOFF2 ↓': 'הורדת הגופן <bdi>TTF + WOFF2</bdi> ↓',
        'Download PDF ↓': 'הורדת PDF באנגלית ↓',
        '.action{display:inline-flex;': '.action{display:inline-flex;gap:.3em;',
    })


def home(html):
    html = translate(template(html, "index"), {
        "Tip Tipa Variable · טיפ טיפה — Tom Bigelajzen": f"טיפ טיפה · גופן משתנה — {DESIGNER}",
        "<bdi>Tom Bigelajzen</bdi>": f"<bdi>{DESIGNER}</bdi>",
        "Try Tip Tipa Variable in English and Hebrew. Adjust Drip, Splatter and Weight and download the open-source font by Tom Bigelajzen.":
            "כאן אפשר לשחק עם הטפטוף, ההתזה והמשקל של טיפ טיפה, לכתוב בעברית ובאנגלית ולהוריד את הגופן בחינם.",
        "Tip Tipa Variable · 2.010": "טיפ טיפה · 2.010",
        "Font and specimen": "הגופן ודוגמאות",
        'href="specimen.html"': 'href="specimen-he.html"',
        "View specimen": "לדוגמאות הגופן",
        "Variable font presets": "סגנונות מוכנים",
        **{f">{key} ": f">{value} " for key, value in AXES.items()},
        **{f">{key}</button>": f">{value}</button>" for key, value in PRESETS.items()},
        "Type in either sample. Turn up Drip for more and longer drips. Splatter adds flying drops and splashes.":
            "אפשר לכתוב בשתי הדוגמאות. ציר הטפטוף מאריך את הטיפות התלויות. ציר ההתזה מוסיף טיפות נופלות ונתזים.",
        "English sample": "דוגמה באנגלית",
        "Insert a symbol": "הוספת סמל",
        "Choose a spot in either sample first.": "קליק בטקסט, ואז קליק על הסמל.",
        "A typeface by Tom Bigelajzen, made with AI and a little obsession over details.": CREDIT,
        "SIL Open Font License 1.1": "רישיון הגופן SIL OFL 1.1",
    })
    # Put Hebrew first for mobile, keyboard navigation and initial insertion.
    html = re.sub(r'(<p lang="en".*?</p>)\n(<p role=.*?</p>)', r'\2\n\1', html)
    html = re.sub(r'(<h1>)(<img [^>]+>)(<img [^>]+>)', r'\1\3\2', html)
    return re.sub(r'const names = \[.*?\];',
                  "const names = " + json.dumps(SYMBOLS, ensure_ascii=False) + ";",
                  html, flags=re.S)


def specimen(html):
    return translate(template(html, "specimen"), {
        "Tip Tipa Variable · Specimen · טיפ טיפה": "טיפ טיפה · דוגמאות הגופן",
        "Tip Tipa Variable · Specimen": "טיפ טיפה · דוגמאות הגופן",
        'href="index.html">← Try the font': 'href="index-he.html">→ לנסות את הגופן',
        'href="index.html">Try the font': 'href="index-he.html">לנסות את הגופן',
        "Specimen sections": "פרקי הדוגמאות",
        "Back to top ↑": "לראש העמוד ↑",
    })


LABELS = {
    "Tom Bigelajzen    /    tiptipa.tombigel.com": f"{DESIGNER}    /    tiptipa.tombigel.com",
    **{key.upper(): value for key, value in PRESETS.items()},
    "AXIS STUDY": "צירי הגופן",
    "NAMED INSTANCES": "סגנונות מוכנים",
    "CHARACTER SET": "כל התווים",
    "EXTENDED LATIN": "לטינית מורחבת",
    "CONTEXTUAL ALTERNATES": "צורות חלופיות לפי ההקשר",
    "ONE VARIABLE FONT     /     LATIN + HEBREW": "גופן משתנה אחד     /     עברית ואנגלית",
    "A typeface by Tom Bigelajzen, made with AI and a little obsession over details.": CREDIT,
    "Watch the attached drips grow from one to three on most core letters.":
        "ברוב האותיות, מספר הטיפות התלויות גדל מאחת לשלוש.",
    "Contextual alternates add scattered drops, pairs and occasional splashes.":
        "לפי האותיות שמסביב, מופיעות טיפות בודדות, זוגות ולפעמים גם נתזים.",
    "The strokes thicken and the hanging drops grow with them.":
        "כשהקווים מתעבים, גם הטיפות התלויות גדלות.",
    "Select a row to try these settings in the live specimen.": "לחיצה על שורה פותחת את הגופן עם ההגדרות שלה.",
    "Select a preset to edit it online.": "לחיצה על סגנון מאפשרת לשחק עם ההגדרות שלו.",
    "HEBREW    /    INCLUDING FINAL FORMS": "עברית    /    כולל אותיות סופיות",
    "BASIC LATIN, FIGURES AND SYMBOLS": "אותיות לטיניות, ספרות וסימנים",
    "The two blank cells represent space and nonbreaking space.": "שני התאים הריקים הם רווח רגיל ורווח קשיח.",
    "SYMBOLS    /    STANDARD + PRIVATE USE": "סמלים    /    תקניים ובשימוש פרטי",
    "35 symbols use all three axes. The two water drops vary in weight only. The thin iron stays fixed.":
        "35 סמלים מגיבים לכל שלושת הצירים. שתי טיפות המים משתנות רק במשקל. המגהץ הדק נשאר קבוע.",
    "LATIN-1    /    LATIN EXTENDED-A    /    ROMANIAN COMMA FORMS":
        "לטינית 1    /    לטינית מורחבת A    /    אותיות רומניות עם פסיק תחתון",
    "124 ALTERNATES": "124 צורות חלופיות",
    "With calt enabled, even a single symbol can shed drops.":
        "כשהאפשרות לצורות חלופיות לפי ההקשר (calt) פעילה, גם סמל בודד יכול לטפטף.",
    "Set Splatter to zero to keep only the attached drips.":
        "כדי להשאיר רק את הטיפות המחוברות לאותיות, מכוונים את ציר ההתזה לאפס.",
    "Try the three sliders at tiptipa.tombigel.com": "אפשר לשחק עם שלושת הצירים באתר tiptipa.tombigel.com",
}


def caption(s):
    if s.startswith("TIP TIPA VARIABLE"):
        parts = re.split(r" +/ +", s)
        if parts[1] == "AXIS STUDY":
            parts[-1] = {"WILD": "טפטוף", "DROP": "התזה", "WGHT": "משקל"}[parts[-1]]
        return "    /    ".join(["טיפ טיפה"] + [LABELS.get(t, t) for t in parts[1:]])
    if s.startswith(tuple(AXES)):
        for key, value in AXES.items():
            s = s.replace(key, value)
        return s
    return LABELS.get(s, s)
