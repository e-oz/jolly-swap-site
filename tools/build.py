#!/usr/bin/env python3
"""Builds the static site from src/ into the repository root.

Usage: python3 -I tools/build.py

English pages go to the root (index.html is the App Store support URL, privacy.html the privacy policy URL); every
other language goes to its own folder. Each page is src/pages/<code>/<page>.html, a body fragment; the words around
it (navigation, titles, footer, dates) are src/i18n/<code>.json. Fragments may hold these placeholders, which every
language keeps as they are:

  [[piece NAME]]          a piece picture from img/pieces (an inline icon)
  [[tile NAME | CAPTION]] a piece picture with a caption under it
  [[board ROW / ROW ...]] a small board; cells are separated by spaces:
                          r p m c o s       the six Sweets pieces
                          R C B F X         row, column, burst, flyer, colour specials
                          k l w1 w2 w3      crate, lock, wafer layers
                          G                 big blocker (top-left cell of its 2x2; the other three are "g")
                          #  .              hole, empty cell
                          a trailing * marks a cell, a leading _ puts a floor tile under it
  [[coin]] [[heart]] [[flame]]  the game's coin and life, and the flame that marks a super hard level
  [[seasons]]             the seasonal worlds with their dates ("date_first" in i18n: the 1st of a month, e.g. "1er {m}")
  [[events]]              the event worlds with their celebrations ("events" in i18n, one line per world id)
  [[worlds]]              every world with its picture and six pieces
"""
import html
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
SRC = SITE / "src"
PAGES = ["index", "play", "specials", "boosters", "board", "levels", "shop", "worlds", "help", "privacy"]
ICONS = {"index": "home", "play": "ribbon", "specials": "special-flyer", "boosters": "booster-pick",
         "board": "blocker-crate", "levels": "flame", "shop": "coin", "worlds": "worlds", "help": "settings",
         "privacy": "lock-icon"}
APP_STORE = "https://apps.apple.com/app/id6835153643"
SITE_URL = "https://e-oz.github.io/jolly-swap-site/"

PIECES = {"r": "ribbon", "p": "praline", "m": "mint", "c": "crescent", "o": "rosette", "s": "spiral",
          "R": "special-row", "C": "special-column", "B": "special-burst", "F": "special-flyer", "X": "special-colour",
          "k": "blocker-crate", "l": "blocker-lock", "w1": "blocker-wafer-1", "w2": "blocker-wafer-2",
          "w3": "blocker-wafer-3", "G": "blocker-big-1"}

SVG = {
    "coin": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="#f5b70a" '
            'stroke="#b67a00" stroke-width="1.5"/><path d="M12 5.2l2 4.3 4.6.5-3.4 3.1 1 4.6-4.2-2.4-4.2 2.4 1-4.6'
            '-3.4-3.1 4.6-.5z" fill="#fff6c8"/></svg>',
    "heart": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-8.5-5.3-8.5-11.2A4.8 4.8 0 0 '
             '1 12 7a4.8 4.8 0 0 1 8.5 2.8C20.5 15.7 12 21 12 21z" fill="#db2e4c"/></svg>',
    "flame-glyph": '<path d="M12 2.5c.6 3.2 4.8 5.4 4.8 10.2a4.8 4.8 0 0 1-9.6 0c0-2.2 1.2-3.6 2.2-4.6.2 1.7.9 2.6 '
                   '1.8 3 0-3.5.1-6 .8-8.6z" fill="#fff"/>',
    "home": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11.5 12 4l9 7.5V20a1 1 0 0 1-1 '
            '1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" fill="currentColor"/></svg>',
    "worlds": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="2.5" y="5" width="13" height="15" '
              'rx="2.5" fill="#0fa4ad"/><rect x="8.5" y="3" width="13" height="15" rx="2.5" fill="#ffad0d" '
              'stroke="#fff" stroke-width="1.5"/></svg>',
    "lock-icon": '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="4.5" y="10" width="15" '
                 'height="11" rx="2.5" fill="currentColor"/><path d="M8 10V7.5a4 4 0 0 1 8 0V10" fill="none" '
                 'stroke="currentColor" stroke-width="2.2"/></svg>',
}


def flame_badge() -> str:
    return f'<span class="badge flame" aria-hidden="true"><svg viewBox="0 0 24 24">{SVG["flame-glyph"]}</svg></span>'


def icon(name: str, prefix: str) -> str:
    if name == "flame":
        return flame_badge()
    if name in SVG:
        return SVG[name]
    return f'<img class="icon" src="{prefix}img/pieces/{name}.webp" alt="" width="24" height="24">'


def board(spec: str, prefix: str) -> str:
    rows = [row.split() for row in spec.split("/")]
    width = max(len(row) for row in rows)
    cells = []
    for y, row in enumerate(rows):
        for x, token in enumerate(row):
            if token == "g":
                continue
            floor = token.startswith("_")
            marked = token.endswith("*")
            code = token.strip("_*")
            classes = ["cell"]
            if floor:
                classes.append("floor")
            if marked:
                classes.append("marked")
            style = f"grid-row:{y + 1};grid-column:{x + 1}"
            if code == "#":
                classes.append("hole")
            if code == "G":
                classes.append("big")
                style = f"grid-row:{y + 1}/span 2;grid-column:{x + 1}/span 2"
            content = ""
            if code in PIECES:
                content = f'<img src="{prefix}img/pieces/{PIECES[code]}.webp" alt="" loading="lazy">'
            elif code not in ("#", "."):
                raise ValueError(f"unknown board cell {token!r} in {spec!r}")
            cells.append(f'<span class="{" ".join(classes)}" style="{style}">{content}</span>')
    return (f'<span class="board" style="--cols:{width}" role="img" aria-hidden="true">'
            + "".join(cells) + "</span>")


def month_day(text: str, words: dict) -> str:
    month, day = (int(part) for part in text.split("-"))
    pattern = words.get("date_first", words["date"]) if day == 1 else words["date"]
    return pattern.format(d=day, m=words["months"][month - 1])


def seasons(worlds: list, code: str, words: dict, prefix: str) -> str:
    rows = []
    for world in worlds:
        if world["kind"] != "season":
            continue
        start, end = (month_day(part, words) for part in world["season"])
        rows.append(f'<li><img src="{prefix}img/worlds/{world["id"]}.webp" alt="" loading="lazy">'
                    f'<span><strong>{html.escape(world["title"][code])}</strong>'
                    f'<span class="muted">{words["season_range"].format(start=start, end=end)}</span></span></li>')
    return '<ul class="seasons">' + "".join(rows) + "</ul>"


def events(worlds: list, code: str, words: dict, prefix: str) -> str:
    by_id = {world["id"]: world for world in worlds if world["kind"] == "event"}
    if set(words["events"]) != set(by_id):
        raise ValueError(f"{code}: events mismatch: extra={sorted(set(words['events']) - set(by_id))}, "
                         f"missing={sorted(set(by_id) - set(words['events']))}")
    rows = [f'<li><img src="{prefix}img/worlds/{world_id}.webp" alt="" loading="lazy">'
            f'<span><strong>{html.escape(by_id[world_id]["title"][code])}</strong>'
            f'<span class="muted">{html.escape(text)}</span></span></li>'
            for world_id, text in words["events"].items()]
    return '<ul class="seasons">' + "".join(rows) + "</ul>"


def world_cards(worlds: list, code: str, words: dict, prefix: str) -> str:
    cards = []
    for world in worlds:
        title = html.escape(world["title"][code])
        items = "".join(f'<img src="{prefix}img/items/{item["file"]}" alt="{html.escape(item["name"][code])}" '
                        f'title="{html.escape(item["name"][code])}" width="48" height="48" loading="lazy">'
                        for item in world["items"])
        season = ""
        if world["kind"] == "season":
            start, end = (month_day(part, words) for part in world["season"])
            season = (f'<span class="tag">{words["seasonal"]} · '
                      f'{words["season_range"].format(start=start, end=end)}</span>')
        elif world["kind"] == "event":
            season = f'<span class="tag">{words["event"]}</span>'
        cards.append(f'<li class="world"><img class="poster" src="{prefix}img/worlds/{world["id"]}.webp" alt="" '
                     f'loading="lazy" width="800" height="450"><span class="name">{title}</span>{season}'
                     f'<span class="items">{items}</span></li>')
    return '<ul class="worlds">' + "".join(cards) + "</ul>"


def expand(fragment: str, code: str, words: dict, worlds: list, prefix: str) -> str:
    def replace(match: re.Match) -> str:
        name, _, argument = match.group(1).strip().partition(" ")
        argument = argument.strip()
        if name == "piece":
            return f'<img class="inline" src="{prefix}img/pieces/{argument}.webp" alt="" width="28" height="28">'
        if name == "tile":
            picture, _, caption = argument.partition("|")
            return (f'<figure class="tile"><img src="{prefix}img/pieces/{picture.strip()}.webp" alt="" '
                    f'loading="lazy"><figcaption>{caption.strip()}</figcaption></figure>')
        if name == "board":
            return board(argument, prefix)
        if name in ("coin", "heart"):
            return SVG[name]
        if name == "flame":
            return flame_badge()
        if name == "seasons":
            return seasons(worlds, code, words, prefix)
        if name == "events":
            return events(worlds, code, words, prefix)
        if name == "worlds":
            return world_cards(worlds, code, words, prefix)
        raise ValueError(f"unknown placeholder {match.group(0)!r}")

    return re.sub(r"\[\[(.+?)\]\]", replace, fragment).replace('src="img/', f'src="{prefix}img/')


def contents(body: str, words: dict) -> tuple[str, str]:
    """Gives every h2 an id and returns the body with the page's own table of contents."""
    entries = []

    def anchor(match: re.Match) -> str:
        attributes, title = match.group(1), match.group(2)
        found = re.search(r'id="([^"]+)"', attributes)
        if not found:
            raise ValueError(f"h2 without id: {title}")
        entries.append((found.group(1), re.sub(r"<[^>]+>", "", title)))
        return match.group(0)

    re.sub(r"<h2([^>]*)>(.*?)</h2>", anchor, body)
    if len(entries) < 3:
        return body, ""
    links = "".join(f'<li><a href="#{key}">{title}</a></li>' for key, title in entries)
    return body, f'<nav class="toc" aria-label="{words["on_this_page"]}"><p>{words["on_this_page"]}</p><ol>{links}</ol></nav>'


def lead_and_contents(body: str, toc: str) -> str:
    """Puts the page's table of contents after its lead paragraph."""
    if body.startswith('<p class="lead">'):
        end = body.index("</p>") + len("</p>")
        return body[:end] + "\n" + toc + body[end:]
    return toc + body


def page_path(code: str, page: str, languages: dict) -> str:
    folder = "" if code == "en" else languages[code]["folder"] + "/"
    return folder + ("index.html" if page == "index" else f"{page}.html")


def link(code: str, page: str, languages: dict, prefix: str) -> str:
    path = page_path(code, page, languages)
    return prefix + (path[: -len("index.html")] or "./" if path.endswith("index.html") else path)


def render(code: str, page: str, languages: dict, worlds: list) -> str:
    words = languages[code]
    prefix = "" if code == "en" else "../"
    fragment = (SRC / "pages" / code / f"{page}.html").read_text()
    body, toc = contents(expand(fragment, code, words, worlds, prefix), words)
    meta = words["pages"][page]
    title = meta["title"] if page == "index" else f'{meta["title"]} · {words["site_name"]}'

    nav = "".join(
        f'<li><a href="{link(code, name, languages, prefix)}"'
        f'{" aria-current=\"page\"" if name == page else ""}>{icon(ICONS[name], prefix)}'
        f'<span>{words["pages"][name]["nav"]}</span></a></li>' for name in PAGES)
    switcher = "".join(
        f'<li><a href="{link(other, page, languages, prefix)}" hreflang="{languages[other]["html_lang"]}" '
        f'lang="{languages[other]["html_lang"]}"{" aria-current=\"true\"" if other == code else ""}>'
        f'{languages[other]["name"]}</a></li>' for other in languages)
    alternates = "".join(
        f'<link rel="alternate" hreflang="{languages[other]["html_lang"]}" '
        f'href="{SITE_URL}{page_path(other, page, languages).removesuffix("index.html")}">' for other in languages)
    alternates += (f'<link rel="alternate" hreflang="x-default" '
                   f'href="{SITE_URL}{page_path("en", page, languages).removesuffix("index.html")}">')

    position = PAGES.index(page)
    steps = []
    if position > 0:
        before = PAGES[position - 1]
        steps.append(f'<a class="prev" href="{link(code, before, languages, prefix)}"><span>{words["previous"]}</span>'
                     f'{words["pages"][before]["nav"]}</a>')
    if position < len(PAGES) - 1:
        after = PAGES[position + 1]
        steps.append(f'<a class="next" href="{link(code, after, languages, prefix)}"><span>{words["next"]}</span>'
                     f'{words["pages"][after]["nav"]}</a>')

    suggestion = ""
    if code == "en":
        offers = {languages[other]["html_lang"]: [link(other, page, languages, ""), languages[other]["read_here"]]
                  for other in languages if other != "en"}
        suggestion = ('<p id="suggest" class="suggest" hidden></p><script>(function(){var o='
                      + json.dumps(offers, ensure_ascii=False)
                      + ';var l=(navigator.languages||[navigator.language||""]);for(var i=0;i<l.length;i++){'
                        'var t=l[i];if(/^en\\b/i.test(t))return;var k=Object.keys(o).find(function(c){'
                        'return t.toLowerCase()===c.toLowerCase()})||Object.keys(o).find(function(c){'
                        'return t.split("-")[0].toLowerCase()===c.split("-")[0].toLowerCase()});if(k){'
                        'var p=document.getElementById("suggest"),a=document.createElement("a");a.href=o[k][0];'
                        'a.lang=k;a.textContent=o[k][1];p.appendChild(a);p.hidden=false;return}}})();</script>')

    return f"""<!doctype html>
<html lang="{words["html_lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{html.escape(meta["description"])}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{SITE_URL}{page_path(code, page, languages).removesuffix("index.html")}">
{alternates}
<link rel="icon" href="{prefix}favicon.png">
<link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png">
<link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
<a class="skip" href="#main">{words["skip"]}</a>
<header class="top">
<a class="brand" href="{link(code, "index", languages, prefix)}"><img src="{prefix}wordmark.png" alt="Jolly Swap" width="150" height="46"></a>
<details class="lang"><summary aria-label="{words["language"]}"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 12h18M12 3c2.6 2.5 3.8 5.5 3.8 9s-1.2 6.5-3.8 9c-2.6-2.5-3.8-5.5-3.8-9S9.4 5.5 12 3z" fill="none" stroke="currentColor" stroke-width="1.8"/></svg><span>{words["name"]}</span></summary><ul>{switcher}</ul></details>
</header>
<div class="layout">
<nav class="pages" aria-label="{words["menu"]}"><ul>{nav}</ul></nav>
<main id="main">
{suggestion}
<h1>{meta["title"]}</h1>
{lead_and_contents(body, toc)}
<nav class="steps" aria-label="{words["menu"]}">{"".join(steps)}</nav>
</main>
</div>
<footer>
<p><a class="store" href="{APP_STORE}">{words["download"]}</a></p>
<p>{words["footer"]}</p>
<p><a href="{link(code, "help", languages, prefix)}#contact">{words["contact"]}</a> · <a href="{link(code, "privacy", languages, prefix)}">{words["pages"]["privacy"]["nav"]}</a></p>
<p>© 2026 Evgeniy Tuboltsev</p>
</footer>
<script>(function(){{var c=document.querySelector('.pages [aria-current="page"]');if(c&&c.scrollIntoView&&window.matchMedia("(max-width: 899px)").matches){{var n=c.closest("ul");n.scrollLeft=c.offsetLeft-(n.clientWidth-c.clientWidth)/2}}}})();</script>
</body>
</html>
"""


def main() -> None:
    order = json.loads((SRC / "languages.json").read_text())
    languages = {}
    for code in order:
        path = SRC / "i18n" / f"{code}.json"
        if path.exists() and all((SRC / "pages" / code / f"{page}.html").exists() for page in PAGES):
            languages[code] = json.loads(path.read_text())
    worlds = json.loads((SRC / "data" / "worlds.json").read_text())
    written = 0
    for code in languages:
        for page in PAGES:
            target = SITE / page_path(code, page, languages)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(render(code, page, languages, worlds))
            written += 1
    print(f"{written} pages in {len(languages)} languages: {', '.join(languages)}")


if __name__ == "__main__":
    main()
