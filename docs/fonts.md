# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/Fredoka-wdth-wght.ttf` | Google Fonts, `github.com/google/fonts/tree/main/ofl/fredoka` | OFL 1.1 (`fonts/OFL.txt`) | yes | text in redrawn textures (`tools/gfx.py`) | none; only its letters as pixels go into the patch |
