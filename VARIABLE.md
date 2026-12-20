# Tip Tipa Variable · טיפ טיפה

Version 2.012 by Tom Bigelajzen, licensed under the SIL Open Font License 1.1.

A typeface by Tom Bigelajzen, made with AI and a little obsession over details. Tom reviewed successive proofs and directed refinements to the Latin and Hebrew letterforms, spacing, kerning and the way the drips change across the three axes.

Hebrew letters have a median body height of 690 units alongside 798-unit Latin capitals. The outlines, drips, spacing and Hebrew kerning scale together.

Install TipTipa-VF.ttf on desktop or use TipTipa-VF.woff2 on the web. The variable family can coexist with the 1.002 releases. The presets reinterpret the static designs from their original stroke skeletons.

| Axis | Range | Default | Effect |
| --- | --- | --- | --- |
| Drip (`DRIP`) | 0–100 | 40 | One, two and three attached streams at 0, 50 and 100 on most core letters and digits. Lowercase i and l grow two uneven drips. Aleph keeps its drips on the two feet. Lowercase e and f keep their openings clear and gain a second drip above 50. |
| Splatter (`SPLT`) | 0–100 | 60 | Zero suppresses detached drops. At 25 the original static font’s drop pattern returns. At 50 more letters shed drops, at 75 some grow a companion and at 100 clusters and occasional splashes appear. |
| wght | 250–700 | 400 | Stroke thickness and spacing, with matching drip and droplet sizes. |

When upgrading to 2.012, replace `WILD` with `DRIP` and `DROP` with `SPLT` in CSS and saved axis settings. Keep the same numeric values. The former Wild preset is now Drool (נוזל).

Try Tip Tipa and טיפ טיפה with contextual alternates enabled. The original 33 alternates expand to 89 across Latin, Hebrew and digits at higher settings. Frequency depends on the text and the calt feature. Apps that disable calt will show no detached drops. Dots, punctuation and accents can still be separate parts.

```css
@font-face {
  font-family: "Tip Tipa Variable";
  src: url("TipTipa-VF.woff2") format("woff2");
  font-weight: 250 700;
}
.sample {
  font-family: "Tip Tipa Variable", sans-serif;
  font-weight: 520;
  font-variation-settings: "DRIP" 75, "SPLT" 45;
  font-feature-settings: "calt" 1;
}
```

The 408 encoded characters include all 371 from the static release. The axes are most expressive on the core alphabets and digits. Some special letters, below-mark combinations and symbols have no streams. Kerning includes the original static font’s letter pairs and additional pairs for symbols in Latin and Hebrew. Selective TrueType hints align horizontal edges on squares, triangles, horizontal arrows and the styled iron at 16–48 pixels per em. Curved outlines and drips remain unhinted. Check small counters, spacing and accents before production. For fabrication, instantiate at the desired settings and union overlapping contours before extrusion.

## Symbols

The variable release adds 24 standard monochrome symbols. Use plain text presentation when a keyboard also offers a color emoji.

```
♡ ♥ ☆ ★ ✧ ✦ ❀ ✿
○ ● □ ■ △ ▲ ◇ ◆
← ↑ → ↓ ∞ ♪ ♫ •
```

The remaining designs use the Unicode Private Use Area. Choose Tip Tipa Variable and insert by code point or copy from the HTML character chart on page 6.

| Code | Design | Code | Design |
| --- | --- | --- | --- |
| U+F8E0 | Original iron | U+F8E7 | Hollow drop |
| U+F8E1 | Dripping smile | U+F8E8 | Paint splat |
| U+F8E2 | Acid smiley | U+F8E9 | Liquid crown |
| U+F8E3 | Acid heart | U+F8EA | Dripping skull |
| U+F8E4 | Hollow acid heart | U+F8EB | Liquid sun |
| U+F8E5 | Melting star | U+F8EC | Melting peace |
| U+F8E6 | Liquid drop | U+F8ED | Dripping iron |

The thin iron (U+F8E0) stays fixed. The solid and hollow water drops (U+F8E6 and U+F8E7) vary only in weight. The other 35 symbols, including the rounded iron (U+F8ED), respond to all three axes.

Weight changes stroke thickness. Drip grows attached streams. With contextual alternates enabled, Splatter adds detached droplets even to an isolated symbol. Consecutive symbols alternate between shedding and retaining their drops. For a single connected symbol, set Splatter to zero, union the outlines and verify the narrowest joins at print size.

## Building

With the repository requirements installed and Node.js on PATH, run the following from the root.

```sh
python src/variable.py
python src/check_variable.py
```

Serve docs/ for the interactive specimen. The older static build is documented in README.md.
