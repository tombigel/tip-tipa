# Tip Tipa Variable · טיפ טיפה

Version 2.000 design preview by Tom Bigelajzen, licensed under the SIL Open Font License 1.1.

Install TipTipa-VF.ttf on desktop or use TipTipa-VF.woff2 on the web. The variable family can coexist with the 1.002 releases. The presets reinterpret the static designs from their original stroke skeletons.

| Axis | Range | Default | Effect |
| --- | --- | --- | --- |
| WILD | 0–100 | 40 | Attached drips grow from clean outlines to multiple streams. |
| DROP | 0–100 | 60 | Detached drops grow and fall farther below selected letters. Above 78 a smaller companion drop emerges. Zero suppresses them. |
| wght | 250–700 | 400 | Stroke thickness and spacing. |

Try CRAZY and טיפה משוגע with contextual alternates enabled. The same 33 glyphs can receive detached drops. Frequency depends on the text and the calt feature. Apps that disable calt will show no detached drops. Dots, punctuation and accents can still be separate parts.

```css
@font-face {
  font-family: "Tip Tipa Variable";
  src: url("TipTipa-VF.woff2") format("woff2");
  font-weight: 250 700;
}
.sample {
  font-family: "Tip Tipa Variable", sans-serif;
  font-weight: 520;
  font-variation-settings: "WILD" 75, "DROP" 45;
  font-feature-settings: "calt" 1;
}
```

The 371 encoded characters match the static release. The axes are most expressive on the core alphabets and digits. Some special letters, below-mark combinations and symbols have no streams. The logo stays fixed. Kerning uses the Wild spacing pairs throughout. The TrueType outlines are unhinted. Check small counters, spacing and accents before production. For fabrication, instantiate at the desired settings and union overlapping contours before extrusion.

## Building

With the repository requirements installed and Node.js on PATH, run the following from the root.

```sh
python src/variable.py
python src/check_variable.py
```

Serve docs/ for the interactive specimen. The older static build is documented in README.md.
