#!/usr/bin/env python3
"""Copies the game's art and world catalogue into the site.

Usage: python3 -I tools/export_game.py <path to the jolly-swap game checkout>

Writes img/worlds, img/items, img/pieces and src/data/worlds.json. Rerun it for every release, then build.py.
Needs ImageMagick (`magick`).
"""
import json
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
KINDS = ["ribbon", "praline", "mint", "crescent", "rosette", "spiral"]
# The site's language folders, keyed by the game's string-catalogue codes; "en" is the site root.
LANGUAGES = ["en", "ca", "de", "es", "es-419", "fr", "fr-CA", "id", "it", "ja", "ko", "nl", "pl", "pt-BR", "pt-PT",
             "th", "zh-Hant"]
# The pieces that illustrate the rules pages, all from the Sweets world.
PIECES = ["ribbon", "praline", "mint", "crescent", "rosette", "spiral", "special-row", "special-column",
          "special-burst", "special-flyer", "special-colour", "blocker-crate", "blocker-lock", "blocker-wafer-1",
          "blocker-wafer-2", "blocker-wafer-3", "blocker-big-1", "blocker-big-2", "blocker-big-3", "floor",
          "booster-pick", "booster-swap"]


def resize(source: Path, target: Path, width: int, quality: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["magick", str(source), "-resize", f"{width}x>", "-strip", "-quality", str(quality), str(target)],
                   check=True)


def translations(catalogue: dict, english: str) -> dict:
    entry = catalogue["strings"].get(english, {}).get("localizations", {})
    return {lang: entry.get(lang, {}).get("stringUnit", {}).get("value", english) if lang != "en" else english
            for lang in LANGUAGES}


def main(game: Path) -> None:
    art = game / "Resources" / "Art"
    files = {path.name: path for path in art.rglob("*") if path.is_file()}
    catalogue = json.loads((art / "catalogue.json").read_text())
    strings = json.loads((art / "Catalogue.xcstrings").read_text())
    collections = {c["id"]: c for c in catalogue["collections"]}
    appearances = {a["id"]: a for a in catalogue["appearances"]}
    themes = catalogue["themes"]
    # Home's carousel order: the yearly seasons, the last-listed first; the event worlds in catalogue (calendar) order;
    # then the regular worlds.
    order = ([t for t in themes if t.get("seasonDates")][::-1] + [t for t in themes if t.get("eventDates")]
             + [t for t in themes if not t.get("season")])

    worlds = []
    for theme in order:
        collection = collections[theme["collectionID"]]
        appearance = appearances[theme["appearanceID"]]
        resize(files[appearance["wide"]], SITE / "img" / "worlds" / f"{theme['id']}.webp", 800, 72)
        items = []
        for index, kind in enumerate(KINDS):
            name = f"{theme['id']}-{index + 1}.webp"
            resize(files[f"{collection['prefix']}-{kind}.png"], SITE / "img" / "items" / name, 96, 80)
            items.append({"file": name, "name": translations(strings, collection["pieceNames"][kind])})
        dates = theme.get("seasonDates")
        worlds.append({
            "id": theme["id"],
            "title": translations(strings, theme["title"]),
            "kind": "season" if dates else "event" if theme.get("eventDates") else "regular",
            "season": [dates["from"], dates["through"]] if dates else None,
            "items": items,
        })

    sweets = collections["candies"]
    for piece in PIECES:
        resize(files[f"{sweets['prefix']}-{piece}.png"], SITE / "img" / "pieces" / f"{piece}.webp", 160, 82)
    resize(files["game-smart-hint.png"], SITE / "img" / "pieces" / "smart-hint.webp", 160, 82)
    resize(files["home-settings-gear.png"], SITE / "img" / "pieces" / "settings.webp", 120, 82)

    data = SITE / "src" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "worlds.json").write_text(json.dumps(worlds, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(worlds)} worlds, {len(PIECES) + 2} pieces")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
