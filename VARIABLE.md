# Tip Tipa Variable · טיפ טיפה

Version 2.001 design preview by Tom Bigelajzen, licensed under the SIL Open Font License 1.1.

Tip Tipa was fully AI-generated under the creative direction of designer Tom Bigelajzen. Tom reviewed successive proofs and directed refinements to the Latin and Hebrew letterforms, spacing, kerning and the way the drips change across the three axes.

Install TipTipa-VF.ttf on desktop or use TipTipa-VF.woff2 on the web. The variable family can coexist with the 1.002 releases. The presets reinterpret the static designs from their original stroke skeletons.

| Axis | Range | Default | Effect |
| --- | --- | --- | --- |
| WILD | 0–100 | 40 | One, two and three attached streams at 0, 50 and 100 on core letters and digits. |
| DROP | 0–100 | 60 | Zero suppresses detached drops. At 25 the original Wild pattern returns. At 50 more letters shed drops, at 75 some grow a companion and at 100 clusters and occasional splashes appear. |
| wght | 250–700 | 400 | Stroke thickness and spacing, with matching drip and droplet sizes. |

Try CRAZY and טיפה משוגע with contextual alternates enabled. The original 33 alternates expand to 89 across Latin, Hebrew and digits at higher settings. Frequency depends on the text and the calt feature. Apps that disable calt will show no detached drops. Dots, punctuation and accents can still be separate parts.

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
