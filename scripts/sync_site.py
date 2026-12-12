#!/usr/bin/env python3
"""Regenerate the shared parts of every page: head and SEO tags, header and
menu, painted hero, footer and script tags.

The site has no template engine, so this script is the single source for
everything that repeats. Page content (everything inside <main> after the
hero) is left alone, and so are the feed blocks that build_data.py fills.

Usage:
    python3 scripts/sync_site.py            # rewrite pages, sitemap, manifest
    python3 scripts/sync_site.py --check    # exit 1 if any page is out of date

To change a page title, description, hero text, hero painting or verse,
edit PAGES below and run the script. Details: CONTRIBUTING.md.
"""
import json
import re
import sys
from pathlib import Path
from sankey_index import fill as fill_sankey
from hymn_lyrics import full_hymns, hymn_aliases
from resource_library import website_items, categories

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://lmurugu.github.io/perazim-mission-church/"
SITE_PATH = "/perazim-mission-church/"  # used by 404.html, which can be served from any path
NAME = "Perazim Mission Church"
LASTMOD = "2026-11-19"
PHONE = "+254710772227"
WA = "https://wa.me/254710772227"
FB = "https://web.facebook.com/perazim.missioncentre"
YT = "https://www.youtube.com/@perazimchurchembu"
MAP = "https://www.google.com/maps/place/Perazim+Mission+Center+HQ/@-0.5394531,37.4604007,17z/data=!3m1!4b1!4m6!3m5!1s0x18262e00d46a7e0f:0x76bad90e62c7a715!8m2!3d-0.5394585!4d37.4629756!16s%2Fg%2F11b77c1qfz"


READING_COLLECTIONS = {"hymns", "riddles", "jokes", "stories", "facts"}


def wa(text):
    from urllib.parse import quote
    return f"{WA}?text={quote(text)}"


# slug -> (alt text). Images are church photos in assets/church-photos/<file>.webp and .jpg (1280x720).
ART = {
    "prodigal-son": "Church stage with a singer, band and speakers in front of a red and navy backdrop, Perazim Mission Church",
    "sermon-on-the-mount": "Church worship leader singing at a microphone in front of a band and a red and blue stage backdrop, Perazim Mission Church",
    "good-samaritan": "Church congregation with hands raised in worship, in front of purple and red drapes, Perazim Mission Church",
    "five-loaves-two-fish": "Church stage with a worship team and congregation during a service, Perazim Mission Church",
    "calling-the-disciples": "Church stage with red, yellow and navy curtains and a choir in red, Perazim Mission Church",
    "jesus-at-the-door": "Church stage with red, yellow and navy curtains and a choir in red, Perazim Mission Church",
}
# slug -> photo file name under assets/church-photos/ (without extension)
ART_FILE = {
    "prodigal-son": "card-visit",
    "sermon-on-the-mount": "card-sermons",
    "good-samaritan": "card-ministries",
    "five-loaves-two-fish": "card-give",
    "calling-the-disciples": "card-about",
    "jesus-at-the-door": "card-contact",
}

# key '' is the home page. href values are relative to the site root.
PAGES = {
    "": dict(
        title="Perazim Mission Church, Embu | Sunday worship in Ngariama",
        desc="Perazim Mission Church is a Pentecostal and Evangelical church family in Ngariama, Embu, Kenya. Plan a visit, watch sermons and connect with us.",
        nav="Home", art="prodigal-son",
    ),
    "visit": dict(
        title="Plan a Visit | Perazim Mission Church, Embu",
        desc="Plan your first visit to Perazim Mission Church in Ngariama, Embu. Sundays: Bible hour 9:00 AM, main service 10:00 AM. Directions and what to expect.",
        nav="Visit", art="prodigal-son",
        kicker="Plan a visit", h1="We'd love to <em>meet you</em>",
        lead="Join us at the Breakthrough Cathedral, on Siakago Road in Embu. If it’s your first visit, the welcome team can help you find a seat and introduce you to Sunday school.",
        ctas=[("primary", "I'm coming this Sunday", wa("Hello, I'm planning to visit Perazim this Sunday. Please send me directions."), True),
              ("secondary", "Get directions", MAP, True)],
        verse=("The Prodigal Son · Luke 15", "Come to me, all who labor and are heavy laden, and I will give you rest.", "Matthew 11:28 (ESV)"),
    ),
    "sermons": dict(
        title="Sermons | Perazim Mission Church, Embu",
        desc="Watch sermons, seminars and teaching from Perazim Mission Church in Embu, Kenya.",
        nav="Sermons", art="sermon-on-the-mount",
        kicker="Sermons", h1="Messages from <em>the pulpit</em>",
        lead="Watch sermons and Bible teaching from Perazim Mission Church in Embu on our official channels.",
        ctas=[("primary", "Watch on YouTube", YT + "/videos", True), ("secondary", "Church on Facebook", FB, True)],
        verse=("The Sermon on the Mount · Matthew 5", "Your word is a lamp to my feet and a light to my path.", "Psalm 119:105 (ESV)"),
    ),
    "ministries": dict(
        title="Ministries and Fellowships | Perazim Mission Church, Embu",
        desc="Fellowships for gents, ladies and youth, Sunday school, home fellowship, prayer meetings and outreach at Perazim Mission Church in Embu.",
        nav="Ministries", art="good-samaritan",
        kicker="Ministries", h1="Find your place <em>to serve</em>",
        lead="Fellowships, Sunday school, prayer and outreach. Wherever you are in your walk with God, there is a place for you to belong and to serve.",
        ctas=[("primary", "Find a group", wa("Hello, please tell me which groups meet at Perazim and when."), True),
              ("secondary", "Next steps", "next-steps/", False)],
        verse=("The Good Samaritan · Luke 10", "As each has received a gift, use it to serve one another, as good stewards of God's varied grace.", "1 Peter 4:10 (ESV)"),
    ),
    "give": dict(
        title="Give | Perazim Mission Church, Embu",
        desc="Give to Perazim Mission Church in Embu by M-Pesa (Paybill 4069983) or in person on Sunday.",
        nav="Give", art="five-loaves-two-fish",
        kicker="Give", h1="Generosity <em>in action</em>",
        lead="Your tithes and offerings support worship, outreach and care for families in Embu and beyond.",
        ctas=[("primary", "Give with M-Pesa", "#ways", False), ("secondary", "Ask about giving", wa("Hello, I have a question about giving at Perazim."), True)],
        verse=("The boy with five loaves and two fish · John 6", "Each one must give as he has decided in his heart, not reluctantly or under compulsion, for God loves a cheerful giver.", "2 Corinthians 9:7 (ESV)"),
    ),
    "about": dict(
        title="About Us | Perazim Mission Church, Embu",
        desc="Perazim Mission Church is a Pentecostal and Evangelical church in Embu, Kenya, led by Bishop Dr David Mutweri. Our name, our values and our leadership.",
        nav="About", art="calling-the-disciples",
        kicker="About us", h1="The place of <em>great breakthrough</em>",
        lead="Perazim Mission Church is a Pentecostal and Evangelical family of faith in Ngariama, Embu, on the slopes of Mount Kenya.",
        ctas=[("primary", "Plan my visit", "visit/", False), ("secondary", "What we believe", "#beliefs", False)],
        verse=("Jesus calls the first disciples · Matthew 4", "Follow me, and I will make you fishers of men.", "Matthew 4:19 (ESV)"),
    ),
    "contact": dict(
        title="Contact Us | Perazim Mission Church, Embu",
        desc="Contact Perazim Mission Church in Embu, Kenya: call or WhatsApp 0710 772 227, email info@perazimchurch.org, or visit us in Ngariama.",
        nav="Contact", art="jesus-at-the-door",
        kicker="Contact", h1="Get in <em>touch</em>",
        lead="Have a question, a prayer request, or want to visit? We'd love to hear from you.",
        ctas=[("primary", "Chat on WhatsApp", WA, True), ("secondary", "Call 0710 772 227", "tel:" + PHONE, False)],
        verse=("Behold, I stand at the door and knock", "If anyone hears my voice and opens the door, I will come in to him and eat with him, and he with me.", "Revelation 3:20 (ESV)"),
    ),
    "app": dict(
        title="Perazim Android App | Perazim Mission Church, Embu",
        desc="Official Perazim Android app release status and downloads from Perazim Mission Church.",
        nav="Perazim App", art="prodigal-son",
        kicker="Perazim App · Android", h1="Make room <em>for the Word.</em>",
        lead="A verse for the morning. A story you can’t quite place. A passage worth sitting with. Perazim gives each one a place in your day.",
        ctas=[("primary", "See Perazim in action", "#preview", False),
              ("secondary", "Try a Bible game", "#games-preview", False)],
    ),
    "next-steps": dict(
        title="Next steps | Perazim Mission Church, Embu",
        desc="Next steps at Perazim Mission Church, Embu: plan a visit, follow Jesus, be baptised, become a member or request prayer.",
        nav="Next steps", art="prodigal-son", art_pos="30% 50%",
        kicker="Next steps", h1="Where do you go <em>from here?</em>",
        lead="Whether you're visiting for the first time or you've been coming for years, there's a clear next step for you. Pick the one that fits.",
        ctas=[("primary", "Choose your step", "#steps", False), ("secondary", "Plan a visit", "visit/", False)],
        verse=("Come home", "Ask, and it will be given to you; seek, and you will find; knock, and it will be opened to you.", "Matthew 7:7 (ESV)"),
    ),
    "news": dict(
        title="News & Events | Perazim Mission Church, Embu",
        desc="Announcements and upcoming events at Perazim Mission Church in Embu, Kenya.",
        nav="News & events", art="calling-the-disciples", art_pos="70% 50%",
        kicker="News & events", h1="What's <em>happening</em>",
        lead="Find our regular Sunday gatherings and where to check for special events and schedule changes.",
        ctas=[("primary", "Follow us on Facebook", FB, True), ("secondary", "Plan a visit", "visit/", False)],
        verse=("Good news to share", "Tell of his salvation from day to day.", "Psalm 96:2 (ESV)"),
    ),
    "hymns": dict(
        title="English & Kiswahili Hymns | Perazim Mission Church",
        lastmod="2026-12-12", social_image="assets/resources/hymns-social.jpg", social_alt="Illustrated instruments and a lamp for the Perazim hymn library",
        desc="Browse English and Kiswahili hymns, read historical lyrics, and find all 1,200 songs in Ira Sankey’s Sacred Songs and Solos.",
        nav="Hymns", art="sermon-on-the-mount", art_pos="50% 30%",
        kicker="Worship library", h1="English &amp; Kiswahili <em>hymns</em>",
        lead="Find hymns for praise, prayer and the church year. Read historical English and Kiswahili lyrics, or follow the source links to other editions.",
        ctas=[("primary", "Browse the hymns", "#list", False), ("secondary", "Browse 1,200 Sankey hymns", "hymns/sankey/", False)],
        verse=("Come with singing", "Make a joyful noise to the Lord, all the earth! Serve the Lord with gladness! Come into his presence with singing!", "Psalm 100:1–2 (ESV)"),
    ),
    "hymns/sankey": dict(
        title="Sankey’s 1,200 Hymns | Sacred Songs and Solos",
        lastmod="2026-12-12", social_image="assets/resources/hymns-social.jpg",
        social_alt="Illustrated instruments and lamp for the Perazim hymn library",
        desc="Search all 1,200 hymns in Ira Sankey’s Sacred Songs and Solos (1921) by number, opening line or theme, with a scan link for every hymn.",
        nav="Sankey Hymnal", art="sermon-on-the-mount", art_pos="50% 30%",
        kicker="Sacred Songs and Solos · 1921", h1="Sankey’s <em>1,200 hymns</em>",
        lead="Search the complete 1921 hymn index and open the original scanned page for any song.",
        ctas=[("primary", "Find a hymn", "#index", False), ("secondary", "All hymn collections", "hymns/", False)],
    ),
    "riddles": dict(
        title="Bible Riddles With Answers | Perazim Mission Church",
        lastmod="2026-12-13", social_image="assets/resources/riddles-social.jpg", social_alt="Illustrated people of Scripture and a field of mustard plants",
        desc="Solve Bible riddles and everyday puzzles from around Embu. Try your own answer first, then find out why the answer works.",
        nav="Bible riddles", art="good-samaritan", art_pos="60% 50%",
        kicker="Explore Scripture", h1="Bible riddles <em>with answers</em>",
        lead="Try a Bible clue or a puzzle from everyday life around Embu. Give your answer first, then see why the solution works.",
        ctas=[("primary", "Try a riddle", "#start-here", False), ("secondary", "More for the family", "./#family", False)],
        verse=("Jesus taught in stories", "It is the glory of God to conceal things, but the glory of kings is to search things out.", "Proverbs 25:2 (ESV)"),
    ),
    "jokes": dict(
        title="Clean Christian Jokes | Perazim Mission Church",
        lastmod="2026-12-13", social_image="assets/resources/jokes-social.jpg", social_alt="Illustrated church welcome and worship instruments",
        desc="Read short, clean jokes about church, family, school and everyday life in Embu. Find one to tell after Sunday service.",
        nav="Christian jokes", art="five-loaves-two-fish", art_pos="40% 50%",
        kicker="A little joy", h1="Clean <em>Christian jokes</em>",
        lead="The church bell is late. The choir takes the director literally. And somebody is about to ask what happened to the last chapati.",
        ctas=[("primary", "Start with a short joke", "#clean-jokes", False), ("secondary", "More for the family", "./#family", False)],
        verse=("A joyful table", "A joyful heart is good medicine, but a crushed spirit dries up the bones.", "Proverbs 17:22 (ESV)"),
    ),
    "stories": dict(
        title="Christian Short Stories for Families | Perazim",
        desc="Read stories set around Embu and short tales by Kenyan storytellers. Includes fiction, true stories and credited adaptations.",
        lastmod="2026-12-13", nav="Short stories", art="good-samaritan",
        kicker="Read together", h1="Christian <em>short stories</em>",
        lead="Stories worth reading aloud, from familiar places around Embu to the work of Kenyan storytellers. True stories and adaptations are marked.",
        ctas=[("primary", "Find a story", "#start-here", False), ("secondary", "Family resources", "./#family", False)],
    ),
    "facts": dict(
        title="Mind-Blowing Facts, Nature and Faith | Perazim",
        desc="Discover surprising, sourced facts about Embu, Mount Kenya, the Tana and the wider world.",
        lastmod="2026-12-13", nav="Mind-blowing facts", art="prodigal-son",
        kicker="Stay curious", h1="Mind-blowing <em>facts</em>",
        lead="Start close to home. Find out what the Tana does after rain, what grows on the mountain above us, and what Kenya can teach us about the wider world. Follow the source on each card.",
        ctas=[("primary", "Explore the facts", "#start-here", False), ("secondary", "Family resources", "./#family", False)],
    ),
    "privacy": dict(
        title="Privacy | Perazim Mission Church, Embu",
        desc="How the Perazim Mission Church website handles your information: no accounts, no tracking, and the few third-party services it uses.",
        nav="Privacy", art="jesus-at-the-door", art_pos="50% 40%", in_menu=False,
        kicker="Privacy", h1="Your privacy <em>on this site</em>",
        lead="This website does not ask you to sign in, does not run advertising and does not track you. Here is what it does use.",
        ctas=[("primary", "Contact us", "contact/", False)],
        verse=("An open door", "Behold, I stand at the door and knock.", "Revelation 3:20 (ESV)"),
    ),
    "404.html": dict(
        title="Page not found | Perazim Mission Church",
        desc="This page could not be found.",
        nav="", art="jesus-at-the-door", noindex=True, absolute=True,
        kicker="Page not found", h1="We couldn't find <em>that page</em>",
        lead="It may have moved. These links will get you where you need to go.",
        ctas=[("primary", "Go home", "./", False), ("secondary", "Plan a visit", "visit/", False)],
        verse=("Keep knocking", "Seek, and you will find.", "Matthew 7:7 (ESV)"),
    ),
}

MENU = [  # (key, label) in menu order; None = group heading
    ("", "Home"), ("landing", "Welcome"), ("visit", "Visit"), ("sermons", "Sermons"), ("ministries", "Ministries"), ("give", "Give"),
    ("about", "About"), ("contact", "Contact"),
    ("#", "More"), ("next-steps", "Next steps"), ("app", "Perazim App"), ("news", "News & events"),
    ("#", "For the family"), ("hymns", "Hymns"), ("riddles", "Bible riddles"), ("jokes", "Christian jokes"),
]

AMBIENT = [("Grace", "5%", "620px", "0s"), ("Hope", "78%", "1500px", "-3s"), ("Faith", "12%", "2600px", "-5s"),
           ("Psalm 23", "70%", "3400px", "-2s"), ("Love", "20%", "4300px", "-6s"), ("Light", "82%", "5000px", "-4s")]


def page_file(key):
    if key == "404.html":
        return ROOT / "404.html"
    return ROOT / key / "index.html" if key else ROOT / "index.html"


def page_url(key):
    if key == "404.html":
        return SITE + "404.html"
    return SITE + (key + "/" if key else "")


def prefix(key, cfg):
    if cfg.get("absolute"):
        return SITE_PATH
    return "../" * (key.count("/") + 1) if key else ""


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s).replace("&amp;", "&")


def link(href, p):
    """Resolve a page-relative href from PAGES config."""
    if href.startswith(("http", "tel:", "mailto:", "#")):
        return href
    if href.startswith("./"):
        return p + href[2:] if p != "" else href
    return p + href


# ----------------------------------------------------------------- head
def jsonld(key, cfg, main_html):
    url = page_url(key)
    blocks = []
    org = {
        "@context": "https://schema.org", "@type": "Church", "@id": SITE + "#church",
        "name": NAME, "alternateName": "PMC Embu", "slogan": "The Place of Great Breakthrough",
        "description": PAGES[""]["desc"], "url": SITE,
        "logo": SITE + "assets/logo-transparent.png", "image": SITE + "assets/og-default.jpg",
        "address": {"@type": "PostalAddress", "streetAddress": "Siakago Road", "addressLocality": "Embu", "addressRegion": "Embu County", "addressCountry": "KE"},
        "geo": {"@type": "GeoCoordinates", "latitude": -0.5394585, "longitude": 37.4629756},
        "telephone": PHONE, "email": "info@perazimchurch.org", "knowsLanguage": ["en", "sw"],
        "founder": {"@type": "Person", "name": "Bishop Dr David Mutweri"},
        "openingHoursSpecification": [
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Sunday", "opens": "08:00", "closes": "13:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Monday", "opens": "17:30", "closes": "18:30"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Thursday", "opens": "18:00", "closes": "19:00"},
            {"@type": "OpeningHoursSpecification", "dayOfWeek": "Friday", "opens": "19:00", "closes": "20:00"},
        ],
        "sameAs": [FB, YT],
    }
    if key == "":
        blocks.append(org)
        blocks.append({"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "#website", "url": SITE,
                       "name": NAME, "inLanguage": "en", "publisher": {"@id": SITE + "#church"}})
    elif not cfg.get("noindex"):
        crumbs = [("Home", SITE)]
        if key.startswith("hymns/"):
            crumbs.append(("Hymns", page_url("hymns")))
        crumbs.append((cfg["nav"] or cfg["kicker"], url))
        blocks.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]})
        wp = {"@context": "https://schema.org", "@type": "WebPage", "@id": url + "#webpage", "url": url,
              "name": cfg["title"], "description": cfg["desc"], "inLanguage": "en",
              "isPartOf": {"@id": SITE + "#website"}, "about": {"@id": SITE + "#church"}}
        if key in READING_COLLECTIONS:
            categories = re.findall(r'<h3 id="(resource-[a-z-]+-title)">([^<]+)</h3>', main_html)
            # These links are headings in the actual server-rendered collection, not invented rich snippets.
            if categories:
                from html import unescape
                wp["@type"] = "CollectionPage"
                wp["mainEntity"] = {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i+1,
                     "name": unescape(title), "url": url+"#"+anchor.removesuffix("-title")}
                    for i,(anchor,title) in enumerate(categories)
                ]}
        if key == "hymns/sankey":
            wp["@type"] = "CollectionPage"
        if row := cfg.get("lyric"):
            wp["inLanguage"] = row["language"]
            wp["mainEntity"] = {
                "@type": "CreativeWork", "name": row["title"], "inLanguage": row["language"],
                "url": url, "isBasedOn": row["source_url"],
            }
            if row.get("writer"):
                wp["mainEntity"]["author"] = {"@type": "Person", "name": row["writer"]}
            if aliases := hymn_aliases(row):
                wp["mainEntity"]["alternateName"] = aliases
        if key == "about":
            wp["@type"] = "AboutPage"
        if key == "contact":
            wp["@type"] = "ContactPage"
        blocks.append(wp)
        if key == "visit":
            qa = []
            for m in re.finditer(r"<details class=\"faq-item\"[^>]*>\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>", main_html, re.S):
                q, a = strip_tags(m.group(1)).strip(), strip_tags(m.group(2)).strip()
                a = a.replace("&ldquo;", "“").replace("&rdquo;", "”").replace("&rsquo;", "’")
                qa.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}})
            if qa:
                blocks.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": qa})
    return "\n".join('<script type="application/ld+json">\n' + json.dumps(b, indent=2, ensure_ascii=False).replace("<", r"\u003c") + "\n</script>" for b in blocks)


def render_head(key, cfg, main_html):
    p = prefix(key, cfg)
    url = page_url(key)
    img = SITE + cfg.get("social_image", "assets/og-default.jpg")
    fam = "Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@700;800"
    if key == "":
        fam = "Fraunces:wght@600;700&family=" + fam
    robots = "noindex" if cfg.get("noindex") else "index, follow, max-image-preview:large"
    t, d = esc(cfg["title"]), esc(cfg["desc"])
    hero_img = f"{p}assets/life/life-1.webp" if key == "" else f"{p}assets/church-photos/{ART_FILE[cfg['art']]}.webp"
    if cfg.get("lyric") or key in READING_COLLECTIONS:
        hero_img = None
    lines = [
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        f"<title>{t}</title>",
        f'<meta name="description" content="{d}">',
        f'<meta name="robots" content="{robots}">',
        f'<link rel="canonical" href="{url}">',
        '<meta name="color-scheme" content="light dark">',
        '<meta name="theme-color" content="#FFFFFF" media="(prefers-color-scheme: light)">',
        '<meta name="theme-color" content="#07040A" media="(prefers-color-scheme: dark)">',
        f'<link rel="manifest" href="{p}manifest.webmanifest">',
        f'<link rel="icon" href="{p}assets/favicon.ico" sizes="any">',
        f'<link rel="icon" type="image/png" sizes="32x32" href="{p}assets/favicon-32.png">',
        f'<link rel="apple-touch-icon" href="{p}assets/icons/apple-touch-icon.png">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{NAME}">',
        '<meta property="og:locale" content="en_GB">',
        f'<meta property="og:title" content="{t}">',
        f'<meta property="og:description" content="{d}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{img}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{esc(cfg.get("social_alt", NAME + ", Embu: the place of great breakthrough"))}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{t}">',
        f'<meta name="twitter:description" content="{d}">',
        f'<meta name="twitter:image" content="{img}">',
        f'<link rel="preload" as="image" href="{hero_img}" type="image/webp" fetchpriority="high">' if hero_img else "",
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={fam}&display=swap">',
        f'<link rel="stylesheet" href="{p}assets/styles.css">',
        "<script>",
        "  // Apply the saved theme before first paint so the page never flashes. Default: light.",
        "  (function () {",
        "    var t = 'light';",
        "    try { var s = localStorage.getItem('perazim-theme'); if (s === 'dark' || s === 'auto') t = s; } catch (e) {}",
        "    document.documentElement.setAttribute('data-theme', t);",
        "  })();",
        "</script>",
        jsonld(key, cfg, main_html),
    ]
    return "\n".join("  " + l if not l.startswith("<script type") else l for l in lines if l)


# ----------------------------------------------------------------- header / hero / footer
BURGER_DEFS = ('<svg class="burger-defs" width="0" height="0" aria-hidden="true" focusable="false" style="position:absolute">'
               '<defs><linearGradient id="burger-grad" gradientUnits="userSpaceOnUse" x1="4" y1="0" x2="20" y2="0">'
               '<stop offset="0" stop-color="#E17D2F"/><stop offset=".5" stop-color="#C0398F"/><stop offset="1" stop-color="#681A7D"/>'
               '</linearGradient></defs></svg>')


def render_header(key, cfg):
    p = prefix(key, cfg)
    items = []
    for k, label in MENU:
        if k == "#":
            items.append(f'<li class="nav-group" aria-hidden="true">{label}</li>')
            continue
        href = p + (k + "/" if k else "")
        if k == "" and p == "":
            href = "./"
        cur = ' aria-current="page"' if k == key else ""
        items.append(f'<li><a href="{href}"{cur}>{esc(label)}</a></li>')
    ambient = "".join(f'<span style="--x:{x};--y:{y};--d:{d}">{w}</span>' for w, x, y, d in AMBIENT)
    sun = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="18" height="18"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>'
    moon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="18" height="18"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>'
    auto = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="18" height="18"><circle cx="12" cy="12" r="9"/><path d="M12 3v18"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg>'
    home = "./" if p == "" else p
    defs = BURGER_DEFS if key == "" else ""
    return f'''<a class="skip-link" href="#main-content">Skip to content</a>
  <div class="ambient" aria-hidden="true">{ambient}</div>
  <header>
  {defs}<nav class="nav-container" aria-label="Main">
    <a href="{home}" class="brand-wrapper" aria-label="{NAME} home">
      <img src="{p}assets/logo-transparent.png" alt="" class="nav-logo-img" width="38" height="38">
      <span class="brand-title">PERAZIM</span>
    </a>
    <div class="nav-actions">
      <a href="{p}visit/" class="btn btn-primary nav-cta">Plan a Visit</a>
      <button id="theme-toggle" class="theme-toggle" type="button" aria-label="Change colour theme" title="Change colour theme">
        <span class="theme-icon theme-icon-sun" aria-hidden="true">{sun}</span>
        <span class="theme-icon theme-icon-moon" aria-hidden="true">{moon}</span>
        <span class="theme-icon theme-icon-auto" aria-hidden="true">{auto}</span>
      </button>
      <button class="nav-toggle" type="button" aria-controls="site-menu" aria-expanded="false" aria-label="Open menu">
        <svg class="icon-open" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        <svg class="icon-close" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
      </button>
    </div>
    <ul class="nav-links" id="site-menu">{"".join(items)}</ul>
  </nav>
  </header>'''


def picture(p, slug, alt, eager=True, pos=None):
    style = f' style="object-position:{pos}"' if pos else ""
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    f = ART_FILE[slug]
    return (f'<picture class="hero-art"><source srcset="{p}assets/church-photos/{f}.webp" type="image/webp">'
            f'<img src="{p}assets/church-photos/{f}.jpg" alt="{esc(alt)}" width="1280" height="720" {load}{style}></picture>')


def render_app_hero(key, cfg, ctas):
    p = prefix(key, cfg)
    return f'''<section class="app-launch-hero" aria-labelledby="page-title">
      <div class="app-launch-inner">
        <div class="app-launch-content">
          <p class="app-launch-kicker">{esc(cfg["kicker"])}</p>
          <h1 class="editorial-title" id="page-title">{cfg["h1"]}</h1>
          <p class="app-launch-lead">{esc(cfg["lead"])}</p>
          <div class="hero-actions">{"".join(ctas)}</div>
        </div>
        <div class="app-launch-visual" aria-hidden="true">
          <span class="app-campaign-orbit" aria-hidden="true"></span>
          <div class="app-campaign-device app-campaign-secondary"><img src="{p}assets/app-preview/android-reader.webp" alt="" width="553" height="1060" decoding="async"></div>
          <div class="app-campaign-device app-campaign-primary"><img src="{p}assets/app-preview/android-journey.webp" alt="" width="553" height="1060" fetchpriority="high" decoding="async"></div>
          <span class="app-campaign-chip app-campaign-chip-one">01 · Daily Journey</span>
          <span class="app-campaign-chip app-campaign-chip-two">02 · Bible Reader</span>
          <span class="app-launch-caption">perazimchurch.org</span>
        </div>
      </div>
    </section>'''


def render_hero(key, cfg):
    p = prefix(key, cfg)
    ctas = []
    for kind, label, href, ext in cfg["ctas"]:
        cls = "btn btn-primary" if kind == "primary" else "btn btn-secondary"
        rel = ' target="_blank" rel="noopener"' if ext else ""
        ctas.append(f'<a class="{cls}" href="{esc(link(href, p))}"{rel}>{esc(label)}</a>')
    if key == "app":
        return render_app_hero(key, cfg, ctas)
    if key in READING_COLLECTIONS:
        return f'''<section class="reading-hero" aria-labelledby="page-title">
      <div class="reading-hero-copy">
        <p class="kicker">{esc(cfg["kicker"])}</p>
        <h1 id="page-title" class="editorial-title">{cfg["h1"]}</h1>
        <p>{esc(cfg["lead"])}</p>
        <div class="hero-actions">{"".join(ctas)}</div>
      </div>
    </section>'''
    verse_html = ""
    if "verse" in cfg:
        tag, text, ref = cfg["verse"]
        verse_html = f'<figure class="hero-verse"><figcaption>{esc(tag)}</figcaption><blockquote>&ldquo;{esc(text)}&rdquo;</blockquote><cite>{esc(ref)}</cite></figure>'
    return f'''<section class="page-hero" aria-labelledby="page-title">
      {picture(p, cfg["art"], ART[cfg["art"]], True, cfg.get("art_pos"))}
      <div class="hero-glaze"></div>
      <div class="page-hero-inner">
        <div class="hero-card">
          <span class="kicker">{cfg["kicker"].replace("&", "&amp;")}</span>
          <h1 id="page-title" class="editorial-title">{cfg["h1"]}</h1>
          <p class="page-lead">{esc(cfg["lead"])}</p>
          <div class="hero-actions">{"".join(ctas)}</div>
        </div>
{("        " + verse_html + chr(10)) if verse_html else ""}      </div>
    </section>'''


def render_footer(key, cfg):
    p = prefix(key, cfg)
    home = "./" if p == "" else p
    ex = [("visit", "Visit"), ("sermons", "Sermons"), ("ministries", "Ministries"), ("give", "Give"), ("about", "About us"),
          ("next-steps", "Next steps"), ("app", "Perazim App"), ("news", "News &amp; events"), ("contact", "Contact")]
    fam = [("hymns", "Hymns"), ("riddles", "Bible riddles"), ("jokes", "Christian jokes")]
    li = lambda items: "".join(f'<li><a href="{p}{k}/">{l}</a></li>' for k, l in items)
    return f'''<footer class="site-footer">
    <div class="footer-grid">
      <div>
        <a class="footer-brand" href="{home}"><img src="{p}assets/logo-transparent.png" alt="" width="36" height="36">{NAME}</a>
        <p class="footer-tagline">The Place of Great Breakthrough. A Pentecostal and Evangelical church family in Embu, Kenya.</p>
      </div>
      <div>
        <h2>Visit</h2>
        <ul>
          <li>Embu Central Campus</li>
          <li>Siakago Road, Embu</li>
          <li>Sundays: Bible hour 9:00 AM, main service 10:00 AM</li>
          <li><a href="{MAP.replace("&", "&amp;")}" target="_blank" rel="noopener">Get directions</a></li>
        </ul>
      </div>
      <div>
        <h2>Explore</h2>
        <ul>{li(ex)}{li(fam)}</ul>
      </div>
      <div>
        <h2>Connect</h2>
        <ul>
          <li><a href="tel:{PHONE}">0710 772 227</a></li>
          <li><a href="{esc(wa("Hello, I would like to ask about Perazim."))}" target="_blank" rel="noopener">WhatsApp</a></li>
          <li><a href="{esc(wa("Hello, I would like to request prayer."))}" target="_blank" rel="noopener">Need prayer?</a></li>
          <li><a href="mailto:info@perazimchurch.org">info@perazimchurch.org</a></li>
          <li><a href="{FB}" target="_blank" rel="noopener">Facebook</a></li>
          <li><a href="{YT}" target="_blank" rel="noopener">YouTube</a></li>
        </ul>
      </div>
    </div>
    <p class="footer-bottom">&copy; <span data-year>2026</span> {NAME}, Embu, Kenya. <a href="{p}privacy/">Privacy</a></p>
  </footer>'''


# ----------------------------------------------------------------- home hero
def render_home_hero(cfg):
    return f'''<section class="home-hero" aria-labelledby="page-title">
      <div class="home-hero-inner">
        <p class="home-kicker">Perazim Mission Church · Embu, Kenya</p>
        <h1 id="page-title" class="home-title">Worship with us <em>this Sunday.</em></h1>
        <p class="home-lead">Join us at the Breakthrough Cathedral on Siakago Road. Our services are in Kiswahili and English.</p>
        <div class="home-sunday-snapshot" aria-label="Regular Sunday schedule">
          <span><strong>Bible hour</strong> 9:00 a.m.</span>
          <span><strong>Main service</strong> 10:00 a.m.</span>
        </div>
        <div class="hero-actions">
          <a class="btn btn-primary" href="visit/">Plan my visit</a>
          <a class="btn btn-secondary" href="{esc(MAP)}" target="_blank" rel="noopener">Get directions</a>
        </div>
        <p class="home-visit-note"><a href="{esc(wa("Hello, can you confirm this Sunday’s service times at Perazim?"))}" target="_blank" rel="noopener">Confirm this Sunday’s times on WhatsApp</a></p>
      </div>
    </section>'''


# ----------------------------------------------------------------- assemble
MAIN_OPEN = '<main class="main-wrapper" id="main-content">'
HERO_RE = re.compile(r'<!-- chrome:hero -->.*?<!-- /chrome:hero -->', re.S)
OLD_HERO_RE = re.compile(r'\s*<section class="(?:page-hero|hero-island|home-hero)"[^>]*>.*?</section>', re.S)


def split_main(text):
    m = re.search(r'<main class="main-wrapper" id="main-content">(.*?)</main>', text, re.S)
    if not m:
        raise SystemExit("no <main> found")
    inner = m.group(1)
    if "<!-- /chrome:hero -->" in inner:
        rest = inner.split("<!-- /chrome:hero -->", 1)[1]
    else:
        rest = OLD_HERO_RE.sub("", inner, count=1)
    return rest.rstrip() + "\n  "


def breadcrumbs(key, cfg):
    if not key or cfg.get("noindex"):
        return ""
    parent = f'<li><a href="{prefix(key,cfg)}hymns/">Hymns</a></li>' if key.startswith("hymns/") else ""
    return (f'<nav class="page-crumbs" aria-label="Breadcrumb"><ol>'
            f'<li><a href="{prefix(key,cfg)}">Home</a></li>{parent}'
            f'<li aria-current="page">{esc(cfg["nav"] or cfg["kicker"])}</li></ol></nav>')


def lyric_config(row):
    title = row["title"]
    suffix = " Lyrics | Perazim"
    page_title = title + suffix if len(title + suffix) <= 70 else title + " Lyrics"
    if len(page_title) > 70:
        page_title = title[:60].rstrip() + "… Lyrics"
    desc = f"Read the full lyrics of {title}"
    if row.get("writer") and len(desc) + len(row["writer"]) <= 120:
        desc += f" by {row['writer']}"
    desc += ". Find the historical hymn source and more hymns at Perazim Mission Church."
    if len(desc) > 165:
        desc = f"Read the full historical lyrics of {title[:100]}. Includes the original source and related hymns."
    return {"title":page_title, "nav":title, "desc":desc, "art":"sermon-on-the-mount",
            "social_image":"assets/resources/hymns-social.jpg",
            "social_alt":"Illustrated instruments and a lamp for the Perazim hymn library",
            "lastmod":"2026-12-12", "lyric":row}


def lyric_main(key, row, related):
    lang = row["language"]
    title = esc(row["title"])
    topic, _ = categories("hymns")[row["topic"]]
    meta = " · ".join(esc(v) for v in (row.get("writer"),row.get("year"),topic) if v)
    aliases = hymn_aliases(row)
    aka = '<p class="resource-note">Also known as: ' + ", ".join(esc(s) for s in aliases) + '</p>' if aliases else ""
    stanzas = []
    for i, stanza in enumerate(re.split(r"\n[ \t]*\n+", row["lyrics"].strip()), 1):
        lines = stanza.splitlines()
        label = lines.pop(0).strip().removesuffix(":") if re.fullmatch(r"(?:Verse(?: \d+)?|Refrain|Chorus|Stanza \d+)[:.]?", lines[0], re.I) and len(lines)>1 else ""
        heading = f'<h3>{esc(label)}</h3>' if label else ""
        stanzas.append(f'<div class="lyric-stanza">{heading}<p>{"<br>".join(esc(line) for line in lines)}</p></div>')
    siblings = "".join(f'<li><a href="../{slug}/">{esc(other["title"])}</a></li>' for slug,other in related)
    hero = f'<header class="lyric-heading" lang="{lang}"><p class="resource-note">Hymn lyrics · {"Kiswahili" if lang=="sw" else "English"}</p><h1>{title}</h1><p>{meta}</p>{aka}</header>'
    rest = f"""
    <article class="lyric-sheet" aria-labelledby="full-lyrics">
      <h2 id="full-lyrics">Lyrics</h2>
      <div lang="{lang}">{"".join(stanzas)}</div>
      <h2>About this version</h2>
      <p>{esc(row["provenance"])}</p>
      <p><a href="{esc(row["source_url"])}">Read the source edition</a></p>
      <h2>More hymns</h2>
      <ul>{siblings}<li><a href="../">Search all hymns</a></li><li><a href="../sankey/">Open the Sankey hymnal</a></li></ul>
    </article>
  """
    return hero, rest


def build_page(key, cfg, related=(), lyrics=()):
    f = page_file(key)
    row = cfg.get("lyric")
    if row:
        hero, rest = lyric_main(key, row, related)
    else:
        rest = split_main(f.read_text())
        hero = render_home_hero(cfg) if key == "" else render_hero(key, cfg)
    if key == "hymns/sankey":
        rest = fill_sankey(rest, lyrics)
    p = prefix(key, cfg)
    crumb = breadcrumbs(key, cfg)
    crumb_markup = "    " + crumb + "\n" if crumb else ""
    html = f'''<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
{render_head(key, cfg, rest)}
</head>
<body class="page-{key.replace(".html", "").replace("/", "-") or "home"}{" page-hymn-lyrics" if row else ""}">
  <!-- Generated by scripts/sync_site.py: head, header, hero and footer. Edit scripts/sync_site.py, not these regions. -->
  {render_header(key, cfg)}
  {MAIN_OPEN}
    <!-- chrome:hero -->
    {hero}
{crumb_markup}    <!-- /chrome:hero -->{rest}</main>
  {render_footer(key, cfg)}
  <script src="{p}assets/app.js"></script>
</body>
</html>
'''
    return f, html


def sitemap(lyric_pages):
    rows = []
    for key, cfg in (PAGES | lyric_pages).items():
        if cfg.get("noindex"):
            continue
        pri = "1.0" if key == "" else "0.8" if key in ("visit", "sermons", "give", "about", "contact", "ministries") else "0.6"
        lastmod = cfg.get("lastmod", LASTMOD)
        rows.append(f"  <url><loc>{page_url(key)}</loc><lastmod>{lastmod}</lastmod><priority>{pri}</priority></url>")
    # the welcome page is hand-written (landing/index.html) but listed in the menu, so include it too
    rows.append(f"  <url><loc>{SITE}landing/</loc><lastmod>{LASTMOD}</lastmod><priority>0.7</priority></url>")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(rows) + "\n</urlset>\n"


def manifest():
    return json.dumps({
        "name": NAME + ", Embu", "short_name": "Perazim", "description": PAGES[""]["desc"],
        "start_url": "./", "scope": "./", "display": "standalone", "lang": "en",
        "background_color": "#FFFFFF", "theme_color": "#681A7D",
        "icons": [
            {"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "assets/icons/icon-512-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }, indent=2) + "\n"


def main():
    check = "--check" in sys.argv
    outputs = {}
    lyrics = list(full_hymns(website_items(ROOT, "hymns", [])))
    for key, cfg in PAGES.items():
        f = page_file(key)
        if not f.exists():
            print(f"skip {key or 'home'}: {f.relative_to(ROOT)} does not exist yet")
            continue
        path, html = build_page(key, cfg, lyrics=lyrics)
        outputs[path] = html
    lyric_pages = {}
    for slug, row in lyrics:
        key = "hymns/" + slug
        cfg = lyric_config(row)
        lyric_pages[key] = cfg
        related = sorted(((other_slug, other) for other_slug, other in lyrics
                          if other_slug != slug and other["language"] == row["language"]),
                         key=lambda result: (result[1]["topic"] != row["topic"], result[1]["title"].casefold()))[:4]
        path, markup = build_page(key, cfg, related)
        outputs[path] = markup
    for file in (ROOT / "hymns").glob("*/index.html"):
        if file not in outputs and " page-hymn-lyrics" in file.read_text(encoding="utf-8"):
            if check:
                print(f"Removed lyric still has a generated page: {file.relative_to(ROOT)}")
                sys.exit(1)
            file.unlink()
    outputs[ROOT / "sitemap.xml"] = sitemap(lyric_pages)
    outputs[ROOT / "manifest.webmanifest"] = manifest()
    outputs[ROOT / "robots.txt"] = f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n"
    stale = []
    for path, text in outputs.items():
        if not path.exists() or path.read_text() != text:
            stale.append(path.relative_to(ROOT))
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
    if check:
        if stale:
            print("Out of date (run python3 scripts/sync_site.py):", ", ".join(map(str, stale)))
            sys.exit(1)
        print("Shared page parts are up to date.")
    else:
        print(f"Wrote {len(stale)} file(s): " + ", ".join(map(str, stale)))


if __name__ == "__main__":
    main()
