"""Website-only collections, kept separate from the Android feed."""
import hashlib
import html
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse
from hymn_lyrics import hymn_aliases, hymn_slug

CATEGORIES = {
    "hymns": [
        ("worship-praise","Worship & praise","Warm piano keys in amber light"),
        ("prayer-peace","Prayer & peace","A lamp and an olive branch at dusk"),
        ("seasons","Seasons of worship","Evergreen, folded linen and a dawn star"),
        ("grace-faith","Grace & faith","Birds over a path and a quiet stream")],
    "riddles": [
        ("people","People of the Bible","A shepherd’s staff, a crown and a robe"),
        ("stories","Bible stories & events","The ark beneath a clearing storm"),
        ("places-objects","Places & objects","A clay lamp and a stone well"),
        ("teachings","Parables & teachings","Mustard sprouts beside a sunny footpath"),
        ("around-embu","Around Embu","A stepped hillside with rain falling on rooftops")],
    "stories": [
        ("kindness","Kindness","Gift with a warmly tied ribbon"),
        ("courage","Courage","A lantern lighting a mountain trail"),
        ("forgiveness","Forgiveness","A heart carefully mended with golden stitches"),
        ("prayer-trust","Prayer & trust","A candle beside an open prayer book"),
        ("honesty","Honesty","Clear water in a glass, with a reflection"),
        ("family-community","Family & community","Three houses around a shared courtyard tree")],
    "facts": [
        ("nature","Nature","A fern and small mushroom beneath a waxing sun"),
        ("space","Space","A gold-ringed planet against purple space"),
        ("science","Everyday science","A flask with rising bubbles"),
        ("bible-history","Bible & Christian history","An ancient rolled scroll and clay vessel"),
        ("faith-cultures","Faiths & cultures","An arched entrance with geometric colored glass"),
        ("general-knowledge","General knowledge","An open book and gold compass")],
    "jokes": [
        ("curious-johnny","Curious Johnny","A classroom chalkboard and an open book"),
        ("church-leaders","Pastors & priests","A church with a glowing doorway"),
        ("lawyers","Lawyers & court","A courthouse and a wooden gavel"),
        ("heaven-and-hell","Heaven & hell","A gold and purple sky around a doorway"),
        ("church-life","Church life","A welcoming church door and a cup of coffee"),
        ("bible-wordplay","Bible wordplay","A clay jar, an olive twig and a blank scroll"),
        ("family-classroom","Sunday school & family","Colourful pencils and small classroom chairs"),
        ("music-worship","Music & worship","A tambourine and a harp in warm light")],
}
JOKE_SVG_TOPICS = {"curious-johnny", "church-leaders", "lawyers", "heaven-and-hell"}
LABELS = {tab:tab for tab in CATEGORIES}
BASE_RIDDLES = {
    "riddle_1":("people","Genesis 5:21–27"),
    "riddle_2":("stories","Judges 14:5–14"),
    "riddle_3":("people","Genesis 2:7"),
    "riddle_4":("stories","Numbers 22:21–33"),
    "riddle_5":("places-objects","2 Samuel 5:17–20"),
    "riddle_6":("people","Genesis 14:18; Hebrews 7:1–3"),
    "riddle_7":("people","Luke 19:1–10"),
    "riddle_8":("stories","John 6:5–13"),
}
def esc(x):
    return html.escape(str(x), quote=True)
def normalized(x):
    return "".join(ch for ch in unicodedata.normalize("NFKC",str(x)).casefold() if ch.isalnum())
def categories(tab):
    return {k:(label,alt) for k,label,alt in CATEGORIES[tab]}
def safe_link(x):
    return bool(x and isinstance(x,str) and not any(ch.isspace() for ch in x)
                and (p:=urlparse(x)).scheme=="https" and p.hostname and not p.username and not p.password)
def text_key(tab):
    return {"riddles":"question","jokes":"text"}.get(tab, "title")
def adapt_base(tab, items):
    records=[]
    for item in items:
        item=dict(item)
        if tab=="hymns":
            # Existing titles stay discoverable, but unreviewed transcriptions and chord arrangements don't.
            item["lyrics"]=""; item["chords"]=""; item["language"]="en"
            tag=str(item.get("tags","")).casefold()
            item["topic"]="prayer-peace" if "prayer" in tag or "comfort" in tag else "seasons" if "christmas" in tag or "advent" in tag or "easter" in tag else "grace-faith" if "grace" in tag or "faith" in tag else "worship-praise"
            item["rights"]="catalog-only"
        elif tab=="riddles":
            item["topic"],item["reference"]=BASE_RIDDLES.get(item["id"],("stories",""))
            item["difficulty"]=str(item.get("category","")).casefold()
            if item["id"]=="riddle_1":
                item["question"]="I lived 969 years, the longest lifespan recorded in Scripture. My father was Enoch. Who am I?"
            if item["id"]=="riddle_6":
                item["question"]="I was king of Salem and priest of God Most High. Abraham gave me a tenth of everything. Who am I?"
        else:
            # Old jokes remain in the legacy data feed; the public site uses the new original submissions.
            continue
        records.append(item)
    return records
def website_items(root,tab,base):
    items=adapt_base(tab,base)
    path=root/"data"/"website"/f"{tab}.json"
    if not path.is_file():
        if tab in {"stories", "facts"}: raise ValueError(f"Missing site collection: {tab}")
        return items
    payload=json.loads(path.read_text(encoding="utf-8"))
    rows=payload[tab]
    if tab in {"riddles", "jokes", "stories", "facts"} and payload.get("edition") == "embu-editorial":
        items=[]  # Public editorial selection; legacy Android data remains untouched.
    if not isinstance(rows,list):raise ValueError(f"{tab}: site entries must be a list")
    incoming_ids=set(); prior_id={}
    for i,item in enumerate(items): prior_id[item["id"]]=i
    for row in rows:
        item=dict(row);rid=item["id"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{2,100}",rid) or rid in incoming_ids:
            raise ValueError(f"{tab}: malformed or repeated site id")
        incoming_ids.add(rid)
        if item.get("topic") not in categories(tab) or not str(item.get(text_key(tab),"")).strip():
            raise ValueError(f"{tab}: missing title or unknown topic for {rid}")
        if tab=="riddles" and (not item.get("answer") or not item.get("reference") or item.get("difficulty") not in {"easy","medium","hard"}):
            raise ValueError(f"riddles: review answer, reference and difficulty for {rid}")
        def required(keys):
            return all(isinstance(item.get(key), str) and item[key].strip() for key in keys)
        if tab == "stories":
            body = item.get("paragraphs")
            if not required(("title", "summary")) or not isinstance(body,list) or len(body)<2 or not all(isinstance(t,str) and t.strip() for t in body) or len(" ".join(body).split())<55:
                raise ValueError(f"stories: incomplete narrative at {rid}")
        if tab == "stories" and item.get("kind") == "adaptation" and (
            not required(("credit","sourceLabel","licenseLabel")) or not safe_link(item.get("sourceUrl")) or not safe_link(item.get("licenseUrl"))
        ):
            raise ValueError(f"stories: missing adaptation credit, source or licence at {rid}")
        if tab == "facts" and (not required(("title", "fact", "sourceLabel")) or not safe_link(item.get("sourceUrl"))):
            raise ValueError(f"facts: missing content or source at {rid}")
        if tab=="hymns":
            if item.get("language") not in {"en","sw"} or item.get("rights") not in {"catalog-only","public-domain-text"}:
                raise ValueError(f"hymns: missing language/rights status for {rid}")
            if not safe_link(item.get("source_url")):
                raise ValueError(f"hymns: missing secure reviewed source link for {rid}")
            if item.get("lyrics") and (item["rights"]!="public-domain-text" or not item.get("provenance")):
                raise ValueError(f"hymns: missing exact public-domain provenance for {rid}")
        elif tab=="jokes" and item.get("rights")!="perazim-original":
            raise ValueError(f"jokes: only original new material here ({rid})")
        if rid in prior_id:
            items[prior_id[rid]]=item
        else:
            items.append(item)
    if tab == "riddles":
        aliases_file=root/"data"/"website"/"riddle-answer-aliases.json"
        aliases=json.loads(aliases_file.read_text(encoding="utf-8")) if aliases_file.is_file() else {}
        if not isinstance(aliases,dict) or aliases.keys()-{item["id"] for item in items}:
            raise ValueError("riddle answer aliases must use valid riddle IDs")
        for item in items:
            variants=aliases.get(item["id"],[])
            if (not isinstance(variants,list) or len(variants)>12
                or any(not isinstance(a,str) or not normalized(a) or len(a)>160 for a in variants)):
                raise ValueError(f"invalid riddle answer aliases for {item['id']}")
            item["answer_aliases"]=variants
    seen=set(); keep=[]
    for item in reversed(items):
        key=(item.get("language",""),normalized(item[text_key(tab)]))
        if key not in seen: keep.append(item)
        seen.add(key)
    return list(reversed(keep))
def rendered_card(tab,item):
    iid=esc(item["id"])
    meta=""
    extra=""
    if tab=="hymns":
        lang=item.get("language","en")
        label={"en":"English","sw":"Kiswahili"}[lang]
        meta=" · ".join(esc(v) for v in (label,item.get("writer"),item.get("year")) if v)
        lyrics_available=bool(item.get("lyrics"))
        meta += " · " + ("Full lyrics" if lyrics_available else "Source link")
        head=f'<span class="feed-title" lang="{lang}">{esc(item["title"])}</span><span class="feed-meta">{meta}</span>'
        extra=f' data-library-lyrics="{str(lyrics_available).lower()}" data-library-title="{esc(item["title"])}" data-library-aliases="{esc(" ".join(hymn_aliases(item)))}"'
        preview = "\n".join(item.get("lyrics", "").strip().splitlines()[:5]).rstrip()
        body=f'<div class="resource-detail" lang="{lang}"><p class="resource-note">Opening lines</p><pre class="feed-lyrics">{esc(preview)}</pre>' if item.get("lyrics") else '<div class="resource-detail"><p>Catalogue entry. Lyrics are not hosted here.</p>'
        if lyrics_available: body+=f'<p><a href="{hymn_slug(item)}/">Open full lyrics: {esc(item["title"])}</a></p>'
        edition=item.get("provenance")
        if edition: body+=f'<p class="resource-reference">{esc(edition)}</p>'
        link=item.get("source_url")
        if safe_link(link): body+=f'<p><a href="{esc(link)}">See hymn source</a></p>'
        body+='</div>'
        filter_key=lang
    elif tab=="riddles":
        filter_key=item.get("difficulty","easy")
        head=f'<span class="feed-meta">{esc(filter_key.capitalize())}</span><span class="feed-title">{esc(item["question"])}</span>'
        ref=f'<span class="resource-reference">{esc(item["reference"])}</span>' if item.get("reference") else ""
        explanation=f'<p>{esc(item["explanation"])}</p>' if item.get("explanation") else ""
        aliases=item.get("answer_aliases") or []
        extra=' data-riddle-card'
        if aliases:
            extra+=f' data-riddle-aliases="{esc(json.dumps(aliases,ensure_ascii=False,separators=(",",":")))}"'
        head+='<span class="riddle-indicator" data-riddle-indicator hidden></span>'
        body=('<div class="riddle-interaction" data-riddle-interaction></div>'
              f'<div class="resource-detail riddle-solution" data-riddle-solution hidden><p class="resource-note">Official answer</p>'
              f'<strong class="feed-answer">{esc(item["answer"])}</strong>{ref}{explanation}</div>')
    elif tab == "stories":
        filter_key="story"
        head=f'<span class="feed-title">{esc(item["title"])}</span><span class="feed-meta">{esc(item["summary"])}</span>'
        story_kind = {"retelling":"Bible retelling", "adaptation":"Adapted story", "nonfiction":"True story"}.get(item.get("kind"), "Original fiction")
        paragraphs="".join(f"<p>{esc(part)}</p>" for part in item["paragraphs"])
        body=f'<div class="resource-detail collection-reading"><p class="resource-note">{story_kind}</p>{paragraphs}'
        if item.get("takeaway") or item.get("reference"):
            body+='<div class="collection-reflection">'
            if item.get("takeaway"):
                body+=f'<h4>Talk about it</h4><p>{esc(item["takeaway"])}</p>'
            if item.get("reference"):
                body+=f'<p><strong>Read together:</strong> {esc(item["reference"])}</p>'
            body+='</div>'
        if safe_link(item.get("sourceUrl")):
            body+=f'<p class="resource-reference">{esc(item.get("credit",""))} <a href="{esc(item["sourceUrl"])}">{esc(item.get("sourceLabel","Read the source"))}</a>'
            if safe_link(item.get("licenseUrl")):
                body+=f' · <a href="{esc(item["licenseUrl"])}">{esc(item.get("licenseLabel","Licence"))}</a>'
            body+='</p>'
        body+='</div>'
    elif tab == "facts":
        filter_key="fact"
        head=f'<span class="feed-title">{esc(item["title"])}</span>'
        reflection=item.get("reflection", "").strip()
        body=(f'<div class="resource-detail collection-reading"><p>{esc(item["fact"])}</p>'
              f'<p><strong>Source:</strong> <a href="{esc(item["sourceUrl"])}" target="_blank" rel="noopener">{esc(item["sourceLabel"])}</a></p>')
        if reflection:
            body+=f'<div class="collection-reflection"><h4>Christian reflection</h4><p>{esc(reflection)}</p></div>'
        body+='</div>'
    else:
        filter_key="clean"
        head=f'<span class="feed-title">{esc(item["text"])}</span>'
        if not item.get("punchline"):
            return f'<article class="feed-card resource-card feed-joke" id="{iid}" data-resource-card data-filter-key="clean">{head}</article>'
        body=f'<div class="resource-detail"><p class="feed-answer">{esc(item["punchline"])}</p></div>'
    return f'<details class="feed-card resource-card" id="{iid}" data-resource-card data-filter-key="{esc(filter_key)}"{extra}><summary>{head}</summary>{body}</details>'
def html_library(tab,items):
    sr="resource-"+tab
    noun=LABELS[tab]
    used={key:[i for i in items if i.get("topic")==key] for key in categories(tab)}
    lyric_index = ""
    if tab=="hymns":
        revision=hashlib.sha256(json.dumps(items,sort_keys=True).encode()).hexdigest()[:16]
        lyric_index = f' data-library-lyrics-index="../data/website/hymns.json?v={revision}"'
    controls=[f'<div data-resource-library="{tab}"{lyric_index}>']
    if tab=="hymns":
        total_full=sum(bool(row.get("lyrics")) for row in items)
        controls += [f'<p class="resource-note">{total_full} full lyric texts, with source links for other editions. Choose “Full lyrics only” to browse just the songs you can read here.</p>']
    if not items:
        return controls+['<p>No reviewed items published in this collection yet.</p></div>']
    if tab=="hymns":
        featured=("amazing-grace","holy-holy-holy","blessed-assurance","it-is-well-with-my-soul",
                  "what-a-friend-we-have-in-jesus","come-thou-fount-of-every-blessing","rock-of-ages","abide-with-me")
        by_slug={hymn_slug(row):row for row in items if row.get("lyrics")}
        links="".join(f'<li><a href="{slug}/">{esc(by_slug[slug]["title"])}</a></li>' for slug in featured if slug in by_slug)
        if links:
            controls += ['<section class="hymn-featured" aria-labelledby="familiar-hymns-title"><h3 id="familiar-hymns-title">Familiar hymns</h3>'
                         f'<ul>{links}</ul></section>']
    if tab in {"jokes", "riddles", "stories", "facts"}:
        starter = {
            "jokes": ("clean-jokes", "Try these first", "Pick one to tell after Sunday service."),
            "riddles": ("start-here", "Can you solve one?", "Try it yourself or read the clue aloud to someone."),
            "stories": ("start-here", "Three to read aloud", "Pick a true story, a local scene or a credited adaptation."),
            "facts": ("start-here", "Start close to home", "Read the answer, then follow the source if you want to go deeper."),
        }[tab]
        picks = [(item["id"], item.get("featureLabel") or item.get("title") or item[text_key(tab)])
                 for item in items if item.get("featured")][:4]
        links = "".join(f'<li><a href="#{esc(rid)}">{esc(label)}</a></li>' for rid, label in picks)
        if links:
            anchor, heading, blurb = starter
            controls.extend([
                f'<section class="hymn-featured editorial-picks" id="{anchor}" aria-labelledby="library-picks-title">',
                f'<h3 id="library-picks-title">{esc(heading)}</h3>',
                f'<p>{esc(blurb)}</p>',
                f'<ul>{links}</ul></section>',
            ])
    browse_start=len(controls)
    controls+=['<nav class="resource-topics" aria-label="Browse by topic">']
    for key,(label,alt) in categories(tab).items():
        rows=used[key]
        if not rows: continue
        extension = "svg" if tab in {"stories","facts"} or (tab == "jokes" and key in JOKE_SVG_TOPICS) else "webp"
        art_key = "places-objects" if tab == "riddles" and key == "around-embu" else key
        if art_key != key: alt = categories(tab)[art_key][1]
        controls.append(f'<a class="resource-topic" href="#{sr}-{key}"><img src="../assets/resources/{tab}-{art_key}.{extension}" width="512" height="512" loading="lazy" decoding="async" alt="{esc(alt)}"><span>{esc(label)}<small>{len(rows)} {noun}</small></span></a>')
    if tab=="riddles":
        controls+=['</nav>',
                   '<section class="riddle-progress" aria-labelledby="riddle-progress-title" data-riddle-progress hidden>'
                   '<div><h3 id="riddle-progress-title">Your score: <output data-riddle-score>0</output></h3><p data-riddle-tally>No answers yet.</p></div>'
                   '<button type="button" class="btn btn-secondary" data-riddle-reset>Start a new round</button>'
                   '<div class="riddle-reset-confirm" data-riddle-reset-confirm hidden>'
                   '<p id="riddle-reset-explanation">Reset your score and try all riddles again?</p>'
                   '<button type="button" class="btn btn-secondary" data-riddle-cancel>Keep playing</button>'
                   '<button type="button" class="btn btn-primary" data-riddle-confirm aria-describedby="riddle-reset-explanation">Reset score</button>'
                   '</div><p class="riddle-storage-note" data-riddle-storage hidden></p></section>',
                   '<noscript><p>Turn on JavaScript to type an answer, reveal the solution and track your score.</p></noscript>',
                   '<p class="resource-note">Correct answers earn points and incorrect answers subtract points. Easy ±1, Medium ±3, Hard ±5. Each riddle counts once per round. Your score stays in this browser.</p>']
    if tab != "riddles": controls.append("</nav>")
    browse=controls[browse_start:]
    del controls[browse_start:]
    search_start=len(controls)
    controls+=[f'<div class="resource-controls" data-library-controls hidden>',
               f'<label for="{sr}-search">Search {noun}</label><input type="search" id="{sr}-search" autocomplete="off" data-library-search placeholder="Search this collection">',
               f'<label for="{sr}-topic">Topic</label><select id="{sr}-topic" data-library-topic><option value="">All topics</option>']
    controls+=[f'<option value="{key}">{esc(label)}</option>' for key,(label,_) in categories(tab).items() if used[key]]
    controls+=['</select>']
    filter_rows={"hymns":("Language",[("en","English"),("sw","Kiswahili")]),"riddles":("Difficulty",[("easy","Easy"),("medium","Medium"),("hard","Hard")])}
    if tab in filter_rows:
        label,keys=filter_rows[tab]
        controls += [f'<label for="{sr}-filter">{label}</label><select id="{sr}-filter" data-library-filter><option value="">Any {label.lower()}</option>']
        controls += [f'<option value="{key}">{esc(value)}</option>' for key,value in keys]
        controls += ['</select>']
    if tab=="hymns":
        controls += ['<label class="lyrics-only-toggle"><input type="checkbox" data-library-lyrics-only> Full lyrics only</label>']
    controls+=[f'</div><p class="resource-count" data-library-count role="status">{len(items)} {noun}</p>']
    search=controls[search_start:]
    del controls[search_start:]
    controls[1:1]=search
    controls+=browse
    for key,(label,_alt) in categories(tab).items():
        rows=used[key]
        if not rows: continue
        controls += [f'<section class="resource-group" id="{sr}-{key}" data-resource-group="{key}" aria-labelledby="{sr}-{key}-title"><h3 id="{sr}-{key}-title">{esc(label)}</h3>']
        controls += [rendered_card(tab,i) for i in rows]
        controls += ['<button type="button" class="resource-more btn btn-secondary" data-library-more hidden>Show more</button></section>']
    no_match = "No matches. Try a different word or clear the filters."
    if tab == "hymns":
        no_match += ' You can also <a href="sankey/">search the 1,200-hymn Sankey index</a> or <a href="../contact/">suggest a hymn</a>.'
    controls += [f'<p data-library-empty hidden>{no_match}</p>']
    if tab == "hymns":
        controls += ['<div data-library-suggestions hidden><p>Did you mean?</p><ul></ul></div>']
    if tab=="riddles":
        controls+=['<script src="../assets/riddle-game.js" defer></script>']
    return controls+["</div>"]
