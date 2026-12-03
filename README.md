# Jolly Swap guide and support site

The App Store's support URL (`index.html`) and privacy policy URL (`privacy.html`) for Jolly Swap, served by GitHub
Pages from `main`. A static site in the 17 languages the game ships; no cookies, analytics or scripts beyond two
tiny inline ones (scroll the page row to the current page; suggest the reader's language on English pages).

- `src/pages/<language>/<page>.html`: each page's text, an HTML fragment with placeholders (`tools/build.py` lists them).
- `src/i18n/<language>.json`: navigation, page titles, footer and date words.
- `src/data/worlds.json` and `img/`: written by `tools/export_game.py` from the game's catalogue and art.
- Built pages: English in the root, other languages in their own folders. Never edit them by hand.

Rebuild after any change, and for every game release (export first when worlds or art changed):

    python3 -I tools/export_game.py <path to the jolly-swap game checkout>
    python3 -I tools/build.py

The rules for every game's site: `docs/support-sites.md` in the games workspace.
