# Tinta Manuscrita

![Tinta Manuscrita specimen](images/specimen.png)

**Tinta Manuscrita** is a free handwritten serif type family. Every letter was drawn as pen strokes and then inked with a simulated broad-nib pen, so the text looks written by hand but still reads easily in paragraphs. Its proportions follow [Lora](https://github.com/cyrealtype/lora-cyrillic).

Version 2.300 · [SIL Open Font License 1.1](OFL.txt) · Designed by [David Hurtado](https://davidhurtado.ai)

## What makes it different

- **Four styles:** Regular, Italic, Bold and Bold Italic. The italic is not a slanted roman. It has its own handwritten forms: single-storey *a* and *g*, arches that branch from the stem, and exit strokes.
- **Contextual alternates:** every letter comes in four forms. The font picks one based on the letter before it, so double letters (*ll*, *ee*, *mm*) never look stamped. This works automatically in any app with OpenType support.
- **Its own spacing and kerning,** measured on these shapes. A final check makes sure no pair of letters touches in any combination of forms.
- **Ligatures** for *fi, fl, ff, ffi, ffl* in the roman styles.
- **Broad language support:** the full Google Fonts *Latin Core* glyph set (Latin-1, Latin Extended-A and more). It covers most European languages written in Latin script, including Spanish, Catalan, English, French, German, Italian, Portuguese, Dutch, Welsh, the Nordic languages, Polish, Czech, Slovak, Hungarian, Croatian, Slovenian, Romanian, Turkish, the Baltic languages, Maltese and Esperanto.
- **Combining accents:** the combining marks (U+0300 and following) sit in the right place on any letter, so letters without a precomposed form, such as *ǹ* or *ḿ*, still render well. Above capitals they switch to a flatter form.

## Two versions: Tinta Manuscrita and Tinta Manuscrita Suelta

**Tinta Manuscrita is the main family.** If you are not sure which one to use, use this one.

**Tinta Manuscrita Suelta** ("loose" in Spanish) is an alternative. The drawing is the same, written with a slightly shakier hand. The difference is small: at reading sizes you can hardly tell them apart, and it only shows in large headlines. Both families have the same four styles and features.

![Tinta Manuscrita compared with Tinta Manuscrita Suelta](images/tinta-vs-suelta.png)

## Download and install

The fonts are in the [`fonts`](fonts) folder:

| Folder | Contents |
|---|---|
| `fonts/TintaManuscrita/ttf` | Main family for desktop use (Windows, macOS, Linux) |
| `fonts/TintaManuscrita/webfonts` | Main family as WOFF2 for websites |
| `fonts/TintaManuscritaSuelta/ttf` | Alternative family for desktop use |
| `fonts/TintaManuscritaSuelta/webfonts` | Alternative family as WOFF2 for websites |

To get everything at once, use **Code → Download ZIP** at the top of this page.

- **Windows:** select the four `.ttf` files, right-click and choose *Install for all users*.
- **macOS:** double-click each `.ttf` file and click *Install*.
- **Linux:** copy the files to `~/.local/share/fonts` and run `fc-cache -f`.

If you installed an earlier version, uninstall it first.

## Use on the web

Copy the WOFF2 files to your site and point the paths below to them.

```css
@font-face {
  font-family: "Tinta Manuscrita";
  src: url("fonts/TintaManuscrita-Regular.woff2") format("woff2");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: "Tinta Manuscrita";
  src: url("fonts/TintaManuscrita-Italic.woff2") format("woff2");
  font-weight: 400;
  font-style: italic;
  font-display: swap;
}
@font-face {
  font-family: "Tinta Manuscrita";
  src: url("fonts/TintaManuscrita-Bold.woff2") format("woff2");
  font-weight: 700;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: "Tinta Manuscrita";
  src: url("fonts/TintaManuscrita-BoldItalic.woff2") format("woff2");
  font-weight: 700;
  font-style: italic;
  font-display: swap;
}

body {
  font-family: "Tinta Manuscrita", Georgia, serif;
}
```

Contextual alternates, ligatures and kerning are on by default. Avoid `font-variant-ligatures: none`, which would also turn off the alternates.

## OpenType features

| Feature | What it does | Default |
|---|---|---|
| `calt` | Contextual alternates: picks one of four forms for each letter | On |
| `liga` | Standard ligatures (*fi, fl, ff, ffi, ffl*) | On |
| `kern` | Kerning | On |
| `ccmp` | Dotless *i* and *j* under accents, flatter accents above capitals | On |
| `mark` | Places combining accents on their letter | On |

## Quality checks

The fonts pass [Font Bakery](https://github.com/fonttools/fontbakery) with no failures, both the universal profile and the stricter Google Fonts profile (`googlefonts`). A few warnings remain:

- `alt_caron` for ď, ľ, ť and Ľ, on purpose. These letters use the apostrophe-style caron, which is the correct form for Czech and Slovak.
- `vendor_id`: the vendor code DHAI is not registered with Microsoft.
- `name/rfn`: the license text keeps Lora's Reserved Font Name. Font Bakery notes this is fine, because this family does not use the name "Lora".
- `outline_jaggy_segments`: a few alternates have a small sharp turn left by the pen simulation.
- `glyphsets/shape_languages`: some optional (auxiliary) letters are missing, such as Ǿ and ǿ for Danish.
- Checks that depend on Google Fonts' own metadata files (`METADATA.pb`, articles, subsets), which only exist once a family is onboarded.

The full reports are in [`docs/fontbakery`](docs/fontbakery). The fonts also pass the OpenType Sanitizer (OTS) used by web browsers.

The TTF files are hinted with ttfautohint for sharper text on Windows. The WOFF2 files are unhinted and smaller, which suits the web.

## Building from source

The fonts are generated entirely by the Python code in [`sources`](sources):

1. Each letter is described as pen strokes: the path and order of each stroke (`glyphs_lc.py`, `glyphs_lc_it.py`, `glyphs_uc.py`, `glyphs_sym.py`, `glyphs_ext.py`).
2. `pen.py` inks those strokes with a simulated broad-nib pen and adds the variation of a real hand (the `HAND` settings).
3. `fit.py` turns the ink into clean curves, with points at the extremes.
4. `spacing.py` and `kerning.py` measure the spacing and kerning on the final shapes.
5. `build_hand.py` assembles the font, the alternates and the OpenType features.
6. `finalize_family.py` sets the family-wide metrics, the STAT table and the web fonts.

You need Python 3.10 or later and the four Lora TTF files (Regular, Italic, Bold, Bold Italic) from the [Lora repository](https://github.com/cyrealtype/lora-cyrillic/tree/main/fonts/ttf). They serve as the reference for proportions and kerning.

```bash
pip install -r sources/requirements.txt
LORA_DIR=/path/to/lora/fonts/ttf ./sources/build_all.sh build
```

This builds all eight fonts into `build/`. To check them:

```bash
pip install "fontbakery[googlefonts]"
fontbakery check-universal build/TintaManuscrita/*.ttf
fontbakery check-googlefonts build/TintaManuscrita/*.ttf
```

The Suelta version uses the same code with stronger hand variation. See the `suelta` option in `sources/build_style.sh`.

## License

The fonts and the code are released under the [SIL Open Font License 1.1](OFL.txt). In short:

- You can use them for free in any project, including commercial ones, and embed them in websites, apps and documents.
- You can modify them. Modified versions must stay under the OFL.
- You cannot sell the fonts by themselves.
- Because part of the design is derived from Lora, no version may be called "Lora" (a Reserved Font Name).

## Credits

- Design: David Hurtado, [DavidHurtado.ai](https://davidhurtado.ai)
- Proportions and kerning reference: [Lora](https://github.com/cyrealtype/lora-cyrillic) by Olga Karpushina and Alexei Vanyashin (Cyreal), The Lora Project Authors

## Version history

- **2.300** (11 December 2026): Google Fonts requirements. Combining accents with mark positioning, Welsh letters (Ẁ ẁ Ẃ ẃ Ẅ ẅ Ỳ ỳ), a dotted circle (◌), copyright and license strings in the Google Fonts format, and a `meta` table. Existing letters are unchanged.
- **2.200** (10 December 2026): smoother C and G. The top arm of C, c, G and g and the bottom of G no longer wobble, in every style and in the accented forms (Ç, Ć, Č, Ğ, Ģ and the rest).
- **2.100** (10 December 2026): technical review with Font Bakery. Fixes to vertical metrics, STAT table, ligature carets, font names, equal-width math signs, and the shapes of ß and §. Smaller files.
- **2.000** (10 December 2026): full family (Italic, Bold and Bold Italic added), own spacing and kerning, cleaner outlines.
- **1.100** (9 December 2026): three drawn alternates per letter, chosen by context.
- **1.000** (9 December 2026): second pass on every letter, Latin Extended-A and new symbols.
- **0.004** (9 December 2026): first broad-nib version (Latin-1).
