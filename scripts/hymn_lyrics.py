"""Stable links and reviewable, crawlable lyric pages. No stub pages for catalog entries."""
import re
import unicodedata

ALIASES = {
    "amazinggracehowsweetthesound": ("Amazing Grace",),
    "holyholyholylordgodalmighty": ("Holy Holy Holy",),
    "whenasurveythewondrouscross": ("When I Survey",),
    "itiswellwithmysoul": ("When Peace Like a River",),
    "blessedassurancejesusismine": ("Blessed Assurance", "Jesus Is Mine"),
    "howgreatthouart": ("O Lord My God",),
    "joytotheworldthelordiscome": ("Joy to the World",),
    "greatisthyfaithfulness": ("Morning by Morning",),
    "whatafriendwehaveinjesus": ("What a Friend",),
}


def slugify(value):
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def hymn_slug(item):
    title = item["title"]
    stem = re.sub(r"\s*\([^()]*\)\s*$", "", title).strip()
    key = re.sub(r"[^a-z0-9]", "", title.lower())
    if key == "holyholyholylordgodalmighty":
        stem = "Holy Holy Holy"
    elif key == "blessedassurancejesusismine":
        stem = "Blessed Assurance"
    elif key == "joytotheworldthelordiscome":
        stem = "Joy to the World"
    slug = item.get("slug") or slugify(stem)
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug == "sankey":
        raise ValueError("Invalid public lyric slug: " + str(slug))
    return slug


def hymn_aliases(item):
    key = re.sub(r"[^a-z0-9]", "", item["title"].lower())
    names = item.get("aliases", [])
    if not isinstance(names, list) or any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("Invalid hymn aliases for " + item["id"])
    return list(dict.fromkeys((*names, *ALIASES.get(key, ()))))


def full_hymns(rows):
    seen_slugs = set()
    for item in rows:
        if not item.get("lyrics"):
            continue
        slug = hymn_slug(item)
        if slug in seen_slugs:
            raise ValueError("Repeated full-lyrics slug: " + slug)
        seen_slugs.add(slug)
        yield slug, item
