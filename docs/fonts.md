# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/thin_font.txt` | drawn for this project | same as the repo | yes | commentary, all names, endings, challengers, most drawn labels | - |
| `tools/bold_font.txt` | drawn for this project | same as the repo | yes | title choices, Fuji Television, The End, RETIRE (`tools/graphics.py`) | - |

The other English letters are the game's own 8x8 font (block `0082A0`), which stays in the player's ROM; the patch adds the driver names to it.
