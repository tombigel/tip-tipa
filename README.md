# Tip Tipa · טיפ טיפה

A dripping Latin and Hebrew display family by Tom Bigelajzen. The Hebrew name means “a tiny bit” and plays on טיפה, a drop.

[Download OTF + WOFF2](https://github.com/tombigel/tip-tipa/releases/tag/v1.002-preview.2) · [Browse the six-page specimen](Tip-Tipa-Specimen.pdf) · [SIL Open Font License 1.1](OFL.txt)

<img src="preview.png" alt="Tip Tipa in Latin and Hebrew, with stay CRAZY set in Regular, Melt and Wild" width="560">

## Using the fonts

The full download includes two families that can be installed together.

- **Tip Tipa** uses contextual alternates for occasional detached drops.
- **Tip Tipa No Drops** keeps the attached drips and kerning. It omits the `calt` feature and the 33 detached-drop glyphs, even in apps that enable alternates automatically. [Download No Drops only](https://github.com/tombigel/tip-tipa/releases/download/v1.002-preview.2/Tip-Tipa-No-Drops.zip).

Install the OTF files for desktop use. For websites, use the full WOFF2 files in the ZIP and include OFL.txt. The editable landing page uses the complete web fonts. Try **Regular** for rounded letters with hanging drips, **Melt** for a lighter touch, or **Wild** for clusters of drips. Some applications list Melt and Wild as separate families.

Contextual Alternates (`calt`) add occasional detached drops. Try typing **CRAZY** and toggling the feature to see the R change. For single-piece fabrication, turn off contextual alternates and check the outlines for separate parts such as dots and accents.

Both families have 371 encoded characters per style. Coverage includes printable Basic Latin, Latin-1, Latin Extended-A, the Hebrew alphabet including final forms, digits and selected symbols. Hebrew vowel points are outside this preview.

## Preview status

The main alphabets are ready for experimentation. Some glyphs, including ß, ĸ and ſ, still share a single drawing across the styles. All 32 US keyboard punctuation marks and all seven included currency signs ($ ¢ £ ¤ ¥ ₪ €) have individual Regular, Melt and Wild drawings. See page 6 of the specimen. Feedback on spacing, accented words and Hebrew samples is welcome.

These are auto-hinted CFF fonts. This preview has had digital checks only. Test your intended size and material before production.

## Build from source

Use Node.js on PATH and Python 3.12 in a virtual environment. Run these commands from the repository root.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python src/build.py
python src/no_drops.py
python src/check.py
python src/webfonts.py
python src/specimen.py
```

The Node script draws the base letters. The Python build adds symbols, accents, OpenType features and metrics, then runs Adobe otfautohint. The specimen uses HarfBuzz to shape the fonts and draws their outlines into the PDF.

Copyright 2026 Tom Bigelajzen. See [OFL.txt](OFL.txt) for license terms.
