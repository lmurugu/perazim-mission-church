"""Render the complete numbered first-line index from Perazim PR #11."""
from html import escape
from pathlib import Path
import re
import unicodedata

SOURCE = Path(__file__).parent / "sources" / "sankey-1921-index.md"
SCAN = "https://archive.org/details/sacredsongssolos00sank"
THEME = re.compile(r"\| (\d+)–(\d+) \| \[([^\]]+)\]\(#([a-z0-9-]+)\) \|")
ROW = re.compile(r"\| (\d+) \| (.+?) \| \[SSS (\d+), page\]\(" + re.escape(SCAN) + r"/page/n(\d+)/mode/1up\) \|")
OPEN = "<!-- sankey:index -->"
CLOSE = "<!-- /sankey:index -->"


def parse():
    data = SOURCE.read_text(encoding="utf-8")
    themes = [(int(a), int(b), title, slug) for a, b, title, slug in THEME.findall(data)]
    if len(themes) != 40 or len({slug for _, _, _, slug in themes}) != 40:
        raise ValueError("Expected 40 unique Sankey themes")
    if [n for a, b, _, _ in themes for n in range(a, b+1)] != list(range(1, 1201)):
        raise ValueError("Sankey themes must span every number once")
    groups, seen, seen_leaves = {}, [], []
    current = None
    for line in data.splitlines():
        if line.startswith("## "):
            current = line[3:]
        if re.match(r"^\| \d+ \|", line):
            match = ROW.fullmatch(line)
            if not match:
                raise ValueError(f"Invalid hymn entry: {line}")
            n, first, label, leaf = match.groups()
            if n != label or not first.strip() or not 6 <= int(leaf) <= 283:
                raise ValueError(f"Invalid first line or scan link at hymn {n}")
            seen.append(int(n))
            seen_leaves.append(int(leaf))
            groups.setdefault(current, []).append((int(n), first, int(leaf)))
    if seen != list(range(1, 1201)) or seen_leaves != sorted(seen_leaves):
        raise ValueError("Expected hymns 1–1200 in order, each exactly once, with ordered scans")
    for a, b, title, _ in themes:
        if [n for n, _, _ in groups.get(title, [])] != list(range(a, b+1)):
            raise ValueError(f"Section does not match subject index: {title}")
    return themes, groups


def folded(value):
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold())
    return " ".join(words) if len(words) >= 4 else ""


def local_versions(lyrics):
    choices = {}
    for slug, item in lyrics:
        if item["language"] != "en":
            continue
        lines = [line.strip() for line in item["lyrics"].splitlines()
                 if line.strip() and not re.fullmatch(r"(Verse|Stanza) \d+:?", line.strip(), re.I)]
        if not lines:
            continue
        for value in (item["title"], lines[0]):
            if key := folded(value):
                choices.setdefault(key, set()).add(slug)
    return {key: next(iter(slugs)) for key, slugs in choices.items() if len(slugs) == 1}


def render(lyrics=()):
    themes, groups = parse()
    e = escape
    versions = local_versions(lyrics)
    out = [OPEN, '<div data-resource-library="hymns" data-library-limit="8" class="sankey-library">',
           '<div class="resource-controls" data-library-controls hidden>',
           '<label for="sankey-search">Search by hymn number or first line</label>',
           '<input type="search" id="sankey-search" data-library-search autocomplete="off" placeholder="Try 1200 or mighty fortress">',
           '<label for="sankey-topic">Theme</label><select id="sankey-topic" data-library-topic><option value="">All 40 themes</option>']
    out.extend(f'<option value="{slug}">{e(title)} · {a}–{b}</option>' for a,b,title,slug in themes)
    out.extend(['</select><p class="resource-note" role="status" data-library-count>1200 hymns</p></div>',
                '<p data-library-empty hidden>No hymns found. Try a different first line or choose All 40 themes.</p>',
                '<details class="sankey-directory"><summary>Jump to a theme</summary><nav aria-label="Hymnal themes"><ul>'])
    out.extend(f'<li><a href="#{slug}">{e(title)} <span>({a}–{b})</span></a></li>' for a,b,title,slug in themes)
    out.append('</ul></nav></details>')
    for a,b,title,slug in themes:
        out.extend([f'<section class="sankey-group" id="{slug}" data-resource-group="{slug}" aria-labelledby="{slug}-title">',
                    f'<h3 id="{slug}-title">{e(title)}</h3><p class="resource-note">Hymns {a}–{b}</p>',
                    f'<ol class="sankey-list" start="{a}">'])
        for n, first, leaf in groups[title]:
            lyric = versions.get(folded(first))
            scan = f'<a href="{SCAN}/page/n{leaf}/mode/1up" aria-label="Open scanned page for hymn {n}: {e(first)}">{e(first)}</a>'
            if lyric:
                scan = f'<div>{scan}<a class="sankey-local-link" href="../{lyric}/">Read lyrics on Perazim</a></div>'
            out.append(
                f'<li id="hymn-{n}" data-resource-card data-library-number="{n}">'
                f'<span class="sankey-number" aria-hidden="true">{n}</span>{scan}</li>')
        out.append('</ol><button class="btn btn-secondary" type="button" data-library-more hidden>Show more</button></section>')
    out.extend(['</div>', CLOSE])
    return "\n".join(out)


def fill(html, lyrics=()):
    if html.count(OPEN) != 1 or html.count(CLOSE) != 1:
        raise ValueError("Sankey page must contain exactly one generated index block")
    return html.split(OPEN, 1)[0] + render(lyrics) + html.split(CLOSE, 1)[1]
