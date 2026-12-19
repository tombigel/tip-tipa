# Tip Tipa Variable · טיפ טיפה

A Latin and Hebrew display typeface by Tom Bigelajzen. The name means “a tiny bit” in Hebrew and plays on טיפה, a drop.

Tip Tipa was fully AI-generated under the creative direction of designer Tom Bigelajzen. Tom reviewed successive proofs and directed refinements to the Latin and Hebrew letterforms, spacing, kerning and the way the drips change across the three axes.

[Try the sliders](https://tiptipa.tombigel.com/) · [Download TTF + WOFF2](https://tiptipa.tombigel.com/Tip-Tipa-Variable.zip) · [View specimen](https://tiptipa.tombigel.com/specimen.html) · [Download specimen PDF](Tip-Tipa-Specimen.pdf) · [SIL Open Font License 1.1](OFL.txt)

<img src="preview.png" width="480" alt="Tip Tipa in English and Hebrew with Gentle, Regular and Splash samples">

## Variable preview 2.006

| Axis | Range | Default | What changes |
| --- | --- | --- | --- |
| Wildness (`WILD`) | 0–100 | 40 | The number and length of attached drips |
| Drops (`DROP`) | 0–100 | 60 | Detached droplets, pairs and small splashes |
| Weight (`wght`) | 250–700 | 400 | Stroke weight, spacing and drip thickness |

Try Gentle, Melt, Regular, Wild, Splash or Bold. The font has 408 encoded characters and 124 contextual alternates. It includes Latin, Hebrew with final forms, figures, punctuation and selected symbols. Hebrew vowel points are outside this preview.

Install TipTipa-VF.ttf on desktop. For the web, see the [WOFF2 example and design notes](VARIABLE.md). Enable contextual alternates (`calt`) to see detached drops. For fabrication, set Drops to zero, convert the instance to paths and union overlapping outlines. Check dots and accents for separate parts. Test the intended size and material before production.

See the [symbol list and private-use codes](VARIABLE.md#symbols) for the 24 monochrome symbols and 13 new custom designs.

The [earlier static families](https://github.com/tombigel/tip-tipa/releases/tag/v1.002-preview.2) remain available.

## Build from source

Use Python 3.12 with Node.js on PATH. From the repository root run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python src/variable.py
python src/check_variable.py
python src/specimen.py
python -m http.server 8000 --directory docs --bind 127.0.0.1
```

The specimen script generates both docs/specimen.html and the eight-page PDF from the same layout. HarfBuzz shapes the PDF outlines and measures the web samples. The HTML uses the variable webfont and draws isolated alternates and the soft hyphen as paths. The live site is served from docs/. To regenerate the cover thumbnail with Poppler, run `pdftoppm -singlefile -scale-to 1000 -png Tip-Tipa-Specimen.pdf preview`.

To rebuild the legacy static fonts, run src/build.py, src/no_drops.py, src/check.py and src/webfonts.py with Python in that order.

Copyright 2026 Tom Bigelajzen. See [OFL.txt](OFL.txt).
