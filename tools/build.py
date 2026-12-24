#!/usr/bin/env python3
"""Build The Inquirer's Nest.

Usage:  python3 tools/build.py            (publishable site)
        python3 tools/build.py --drafts   (also renders journal drafts, for previewing)

Reads   content/*.json, content/journal/*.md, assets/
Writes  every page of the site into the repository folder (the folder GitHub Pages serves).
Needs   Python 3.9+ and the Markdown package (pip install markdown).
"""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

try:
    import markdown
except ImportError:
    sys.exit("This build needs the Markdown package: pip install markdown")

ROOT = Path(__file__).resolve().parent.parent
C = ROOT / "content"
DRAFTS = "--drafts" in sys.argv

SITE = json.loads((C / "site.json").read_text(encoding="utf-8"))
# A short fingerprint of each asset goes into its link (style.css?v=...), so a browser that kept an
# old copy downloads the new one as soon as the file changes, instead of mixing new pages with old styles.
import hashlib as _hashlib
_A = Path(__file__).resolve().parent.parent / "assets"
VER = {n: _hashlib.sha256((_A / n).read_bytes()).hexdigest()[:10] for n in ("style.css", "site.js")}
BOOKDATA = json.loads((C / "books.json").read_text(encoding="utf-8"))
BOOKS = BOOKDATA["books"]
SUBJECTS = BOOKDATA["subjects"]
ATLAS = json.loads((C / "atlas.json").read_text(encoding="utf-8"))
RESEARCH = json.loads((C / "research.json").read_text(encoding="utf-8"))
NOW = json.loads((C / "now.json").read_text(encoding="utf-8"))
EDITIONS = json.loads((C / "editions.json").read_text(encoding="utf-8"))["editions"]
LEXICON = json.loads((C / "lexicon.json").read_text(encoding="utf-8"))
BY_SLUG = {b["slug"]: b for b in BOOKS}
# CryptoCave's catalog, copied by tools/sync_cave.py. Optional: without it the Nest builds without the cave shelf.
_cave = C / "cryptocave.json"
CAVE = json.loads(_cave.read_text(encoding="utf-8")) if _cave.exists() else None
CAVE_BOOKS = {b["slug"]: b for b in CAVE["books"]} if CAVE else {}
CAVE_URL = CAVE["url"] if CAVE else "https://tasosvoudouris.github.io/"
TERR = {t["slug"]: t for t in ATLAS["territories"]}
FIELD_COLOR = {"Mathematics": SUBJECTS["Mathematics"], "Cryptography": SUBJECTS["Cryptography"],
               "Philosophy": SUBJECTS["Philosophy"], "Physics": SUBJECTS["Physics"]}
SUBJECT_NOTE = {
    "Mathematics": "Structures, proofs and the long climb from definitions to theorems.",
    "Cryptography": "Secrets, proofs and the hardness they rest on.",
    "Physics": "From the atom to the cosmos, and the mathematics in between.",
    "Philosophy": "Questions that come before any answer. Written in Greek; English translations will follow.",
}

GENERATED = ["index.html", "404.html", "about", "study", "library", "reading-room", "journal", "atlas",
             "research", "projects", "publications", "archive", "discover", "preservation", "editions.json", "lexicon"]

# ---------------------------------------------------------------- helpers
e = lambda s: html.escape(str(s or ""), quote=True)


def fmt_date(iso):
    d = dt.date.fromisoformat(str(iso))
    return f"{d.day} {d.strftime('%B')} {d.year}"


def short_date(iso):
    d = dt.date.fromisoformat(str(iso))
    return f"{d.day} {d.strftime('%b')} {d.year}"


def editions_of(slug):
    return sorted([x for x in EDITIONS if x["slug"] == slug], key=lambda x: x["date"], reverse=True)


def lang_attr(b):
    return ' lang="el"' if b.get("lang") == "el" else ""


def link(url, prefix):
    """Content files may use site-relative URLs such as library/geometries/."""
    if re.match(r"^[a-z]+:", url) or url.startswith("#"):
        return url
    url = url if url.endswith((".html", ".pdf", ".json")) else url.rstrip("/") + "/index.html"
    return prefix + url


def ext(url):
    return re.match(r"^https?:", url) is not None


# ------------------------------------------------------------- epigraphs
EPIGRAPHS = {
    "home": ("Πάντες ἄνθρωποι τοῦ εἰδέναι ὀρέγονται φύσει.", "All human beings by nature desire to know.", "Aristotle", "Metaphysics 980a"),
    "about": ("Ἐδιζησάμην ἐμεωυτόν.", "I went in search of myself.", "Heraclitus", "Fragment 101"),
    "library": ("Ψυχῆς ἰατρεῖον.", "A place of healing for the soul.", "Diodorus of Sicily", "Inscription over the library at Thebes, I.49"),
    "reading": ("Μάλα γὰρ φιλοσόφου τοῦτο τὸ πάθος, τὸ θαυμάζειν.", "Wonder is truly the feeling of a philosopher.", "Plato", "Theaetetus 155d"),
    "journal": ("Ὁ δὲ ἀνεξέταστος βίος οὐ βιωτὸς ἀνθρώπῳ.", "The unexamined life is not worth living for a human being.", "Socrates, in Plato", "Apology 38a"),
    "atlas": ("Ἀγεωμέτρητος μηδεὶς εἰσίτω.", "Let no one ignorant of geometry enter.", "Plato's Academy", "Inscription, as handed down by tradition"),
    "research": ("Φύσις κρύπτεσθαι φιλεῖ.", "Nature loves to hide.", "Heraclitus", "Fragment 123"),
    "study": ("Ἓν οἶδα ὅτι οὐδὲν οἶδα.", "I know one thing: that I know nothing.", "Socrates", "As handed down by tradition"),
    "archive": ("Πάντα ῥεῖ.", "Everything flows.", "Heraclitus", "As summarised by Simplicius"),
    "preservation": ("Κτῆμά τε ἐς αἰεὶ μᾶλλον ἢ ἀγώνισμα ἐς τὸ παραχρῆμα ἀκούειν ξύγκειται.", "It was composed as a possession for all time, not as a showpiece to be heard for the moment.", "Thucydides", "History I.22"),
    "lexicon": ("Ἀρχὴ παιδεύσεως ἡ τῶν ὀνομάτων ἐπίσκεψις.", "The beginning of education is the examination of names.", "Antisthenes, in Epictetus", "Discourses I.17.12"),
    "discover": ("Τὸ δὲ ζητούμενον ἁλωτόν, ἐκφεύγει δὲ τἀμελούμενον.", "What is sought can be caught; what is neglected escapes.", "Sophocles", "Oedipus Tyrannus 110"),
}


def epigraph(key, center=False, prefix=None):
    gr, tr, who, work = EPIGRAPHS[key]
    why = f' · <a href="{prefix}about/index.html#greek">why Greek?</a>' if prefix is not None else ""
    return (f'<figure class="epigraph{" center" if center else ""}"><blockquote lang="grc"><p class="gr-row"><span class="gr">«{gr}»</span>'
            f'<span class="who" lang="en">{e(who)}</span></p></blockquote>'
            f'<figcaption><span class="tr-label">English translation{why}</span><span class="tr">{e(tr)}</span>'
            f'<cite>{e(work)}</cite></figcaption></figure>')


def olive(prefix, cls=""):
    return f'<img class="olive {cls}" src="{prefix}assets/art/olive-rule.svg" alt="" aria-hidden="true">'



# --------------------------------------------------------------- emblems
# Line drawings for the generated covers, all in one hand: thin gold strokes.
EMBLEMS = {
    "spiral": '<path d="M60 45m0 0a3 3 0 1 1 5 2a8 8 0 1 1-14-5a14 14 0 1 1 22 15a21 21 0 1 1-31-27a28 28 0 1 1 41 37"/><g fill="currentColor" stroke="none"><circle cx="66" cy="38" r="1.6"/><circle cx="49" cy="52" r="1.6"/><circle cx="78" cy="58" r="1.6"/><circle cx="40" cy="30" r="1.6"/><circle cx="86" cy="24" r="1.6"/><circle cx="31" cy="66" r="1.6"/><circle cx="72" cy="78" r="1.6"/></g>',
    "grid": '<path d="M20 20H100M20 45H100M20 70H100M30 10V80M60 10V80M90 10V80" opacity=".35"/><path d="M14 64L44 8M44 84L74 28M74 84L104 28M8 52L98 70M14 28L104 46"/><path d="M60 45L88 51M60 45L72 22" stroke-width="1.6"/><circle cx="60" cy="45" r="2" fill="currentColor"/>',
    "disc": '<circle cx="60" cy="45" r="38"/><path d="M60 7A38 38 0 0 1 60 83A30 30 0 0 0 60 7Z" opacity=".5"/><path d="M23 36A40 40 0 0 1 96 32M27 62A36 36 0 0 0 95 58M40 13A44 44 0 0 1 42 79M78 12A44 44 0 0 0 80 79"/><circle cx="60" cy="45" r="1.8" fill="currentColor"/>',
    "key": '<circle cx="60" cy="45" r="36"/><circle cx="60" cy="45" r="30" stroke-dasharray="1 4"/><circle cx="60" cy="36" r="8"/><path d="M56 43L52 64H68L64 43"/><path d="M60 3V9M60 81V87M18 45H24M96 45H102"/>',
    "lattice": '<g fill="currentColor" stroke="none"><circle cx="22" cy="74" r="2"/><circle cx="48" cy="68" r="2"/><circle cx="74" cy="62" r="2"/><circle cx="100" cy="56" r="2"/><circle cx="32" cy="50" r="2"/><circle cx="58" cy="44" r="2"/><circle cx="84" cy="38" r="2"/><circle cx="16" cy="32" r="2"/><circle cx="42" cy="26" r="2"/><circle cx="68" cy="20" r="2"/><circle cx="94" cy="14" r="2"/><circle cx="26" cy="8" r="2"/></g><path d="M48 68L74 62M48 68L58 44" stroke-width="1.6"/><path d="M48 68L68 20" stroke-dasharray="2 3"/>',
    "cave": '<path d="M18 80V45A42 42 0 0 1 102 45V80"/><path d="M34 80V48A26 26 0 0 1 86 48V80"/><path d="M60 22V34" stroke-width="2"/><circle cx="60" cy="22" r="0"/><path d="M48 80Q48 66 60 60Q72 66 72 80"/><text x="38" y="88" font-size="9" fill="currentColor" stroke="none" font-family="Georgia">A</text><text x="77" y="88" font-size="9" fill="currentColor" stroke="none" font-family="Georgia">B</text>',
    "venn": '<circle cx="48" cy="38" r="22"/><circle cx="72" cy="38" r="22"/><circle cx="60" cy="58" r="22"/><circle cx="60" cy="45" r="2.2" fill="currentColor"/>',
    "tree": '<path d="M60 12L27 40 14 74M27 40L42 74M60 12L93 40 78 74M93 40L106 74"/><g fill="var(--cover)"><circle cx="60" cy="12" r="5"/><circle cx="27" cy="40" r="5"/><circle cx="93" cy="40" r="5"/><circle cx="14" cy="74" r="5"/><circle cx="42" cy="74" r="5"/><circle cx="78" cy="74" r="5"/><circle cx="106" cy="74" r="5"/></g>',
    "bloch": '<circle cx="60" cy="45" r="36"/><ellipse cx="60" cy="45" rx="36" ry="11"/><ellipse cx="60" cy="45" rx="36" ry="11" stroke-dasharray="2 3" transform="rotate(180 60 45)" opacity="0"/><path d="M60 9V81" opacity=".5"/><path d="M60 45L80 22" stroke-width="1.6"/><circle cx="80" cy="22" r="2.2" fill="currentColor"/><text x="57" y="7" font-size="7" fill="currentColor" stroke="none" font-family="Georgia">|0⟩</text>',
    "atom": '<ellipse cx="44" cy="45" rx="30" ry="10"/><ellipse cx="44" cy="45" rx="30" ry="10" transform="rotate(60 44 45)"/><ellipse cx="44" cy="45" rx="30" ry="10" transform="rotate(-60 44 45)"/><circle cx="44" cy="45" r="2.6" fill="currentColor"/><path d="M78 45C84 33 98 33 98 45C98 57 84 57 78 45C72 33 58 33 58 45" opacity=".0"/><path d="M80 45C84 38 92 38 94 45C96 52 104 52 108 45C104 38 96 38 94 45C92 52 84 52 80 45Z" opacity=".85"/>',
    "fork": '<path d="M60 84V52"/><path d="M60 52C60 38 44 34 34 20M60 52C60 38 76 34 86 20"/><path d="M30 16L38 24M82 24L90 16" stroke-width="1.6"/><circle cx="60" cy="84" r="2" fill="currentColor"/><text x="54" y="42" font-size="14" fill="currentColor" stroke="none" font-family="Georgia" font-style="italic">;</text>',
    "door": '<path d="M38 84V30A22 22 0 0 1 82 30V84Z"/><path d="M38 84H82M30 84H90"/><g fill="currentColor" stroke="none"><circle cx="52" cy="40" r="1.3"/><circle cx="66" cy="30" r="1"/><circle cx="70" cy="54" r="1.4"/><circle cx="56" cy="64" r="1"/><circle cx="62" cy="46" r=".8"/></g><path d="M60 20l1.5 4 4 1.5-4 1.5-1.5 4-1.5-4-4-1.5 4-1.5z" fill="currentColor" stroke="none"/>',
}


def cover(b, prefix, label=True):
    if b.get("cover"):
        return (f'<div class="cover-wrap"><img class="real-cover" src="{prefix}{b["cover"]}" '
                f'alt="Cover of {e(b["title"])}" loading="lazy" width="708" height="1000"></div>')
    color = SUBJECTS[b["subject"]]
    emb = EMBLEMS.get(b.get("emblem") or "key")
    top = f'{e(b["series"])}' if b.get("series") else "The Inquirer's Nest"
    foot = f'No. {b["no"]:02d}'
    return (f'<div class="cover-wrap"><div class="cover" style="--cover:{color}" role="img" aria-label="Cover of {e(b["title"])}">'
            f'<span class="c-top">{top}</span><svg class="c-emblem" viewBox="0 0 120 90" aria-hidden="true">'
            f'<g fill="none" stroke="currentColor" stroke-width=".9" stroke-linecap="round">{emb}</g></svg>'
            f'<span class="c-title"{lang_attr(b)}>{e(b["title"])}</span><span class="c-foot">{foot}</span></div></div>')


def book_status(b):
    eds = editions_of(b["slug"])
    if eds:
        return f'<span class="status has-edition" title="Latest edition">{short_date(eds[0]["date"])}</span>'
    return '<span class="status">In preparation</span>'


def book_card(b, prefix):
    gloss = f'<p class="gloss">{e(b["gloss"])}</p>' if b.get("gloss") else ""
    sub = f'<p{lang_attr(b)}>{e(b["subtitle"])}</p>' if b.get("subtitle") else ""
    return (f'<a class="book" data-subject="{e(b["subject"])}" data-terms="{e(search_terms(b))}" '
            f'href="{prefix}library/{b["slug"]}/index.html">{cover(b, prefix)}'
            f'<div class="book-label"><span class="meta">{e(b["subject"])}</span>{book_status(b)}</div>'
            f'<h3{lang_attr(b)}>{e(b["title"])}</h3>{gloss}{sub}</a>')


def cave_card(b, tag="article"):
    """A dark card for one CryptoCave book; it links out of the Nest."""
    return (f'<{tag} class="cave cave-book" data-subject="CryptoCave" data-terms="{e(b["title"] + " " + b["tagline"] + " " + b["description"])}">'
            f'<p class="eyebrow">book {e(b["num"])} · {b["articles"]} articles</p><h3><a href="{e(b["url"])}">{e(b["title"])}</a></h3>'
            f'<p>{e(b["tagline"])}</p></{tag}>')


def cave_latest(n=3):
    """The newest CryptoCave articles as a list; site.js refreshes it from the live catalog."""
    if not CAVE:
        return ""
    titles = {b["slug"]: b["title"] for b in CAVE["books"]}
    lis = "".join(f'<li><a href="{e(a["url"])}">{e(a["title"])}</a><span>{e(titles.get(a["book"], ""))} · {short_date(a["date"])}</span></li>'
                  for a in CAVE["articles"][:n])
    return f'<ul class="cave-latest" data-cave-latest="{n}" data-catalog="{e(CAVE_URL)}catalog.json">{lis}</ul>'


def search_terms(b):
    return " ".join(filter(None, [b["title"], b.get("gloss"), b.get("subtitle"), b.get("series"), b["subject"],
                                   b.get("desc"), " ".join(b.get("chapters", []))]))


# ---------------------------------------------------------------- layout
NAV = [("about", "About", "about/index.html"), ("library", "Library", "library/index.html"),
       ("research", "Research", "research/index.html"), ("journal", "Journal", "journal/index.html"),
       ("atlas", "Atlas", "atlas/index.html"), ("lexicon", "Lexicon", "lexicon/index.html")]

NEST_MARK = ('<svg viewBox="0 0 64 64" aria-hidden="true" class="mark"><circle cx="32" cy="32" r="30" fill="none" stroke="currentColor" stroke-width="1.4"/>'
             '<circle cx="32" cy="32" r="26" fill="none" stroke="currentColor" stroke-width="1" stroke-dasharray="1 3.2"/>'
             '<path d="M15 38Q32 54 49 38M14 41Q32 30 50 41M18 45Q32 52 46 45" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
             '<path d="M32 40Q30 26 34 15M32 28Q23 28 21 21Q29 21 32 28M32 33Q41 33 44 25Q36 25 32 33" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>')

HEAD_SCRIPT = ("<script>try{if(localStorage.getItem('nest-theme')==='lamp')document.documentElement.dataset.theme='lamp'}catch(e){}</script>")


def page(path, title, body, room="home", nav=None, desc=None, head="", scripts=""):
    depth = path.count("/")
    p = "../" * depth
    full_title = f"{title} · {SITE['title']}" if title else f"{SITE['title']} · {SITE['author']}"
    desc = desc or "The Inquirer's Nest: books, research and a journal by Tasos Voudouris, on cryptography, mathematics and philosophy."
    cur = ' aria-current="page"'
    navhtml = "".join(f'<a href="{p}{href}"{cur if key == nav else ""}>{label}</a>' for key, label, href in NAV)
    navhtml += (f'<a class="search-link" href="{p}discover/index.html"{cur if nav == "discover" else ""} '
                f'aria-label="Search the Nest"><svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true"><circle cx="6.5" cy="6.5" r="5" fill="none" stroke="currentColor" stroke-width="1.4"/><path d="M10.5 10.5L15 15" stroke="currentColor" stroke-width="1.4"/></svg>Search</a>')
    links = "".join(f'<li><a href="{x["url"]}" class="ext">{e(x["label"])}</a></li>' for x in SITE["links"])
    canonical = SITE["base_url"] + (path[:-10] if path.endswith("index.html") else path)
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="author" content="{e(SITE['author'])}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:title" content="{e(title or SITE['title'])}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE['title'])}">
<meta name="theme-color" content="#f4eddf">
<link rel="icon" href="{p}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{p}assets/fonts/eb-garamond-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{p}assets/style.css?v={VER['style.css']}">
<link rel="alternate" type="application/atom+xml" title="The Journal" href="{p}journal/feed.xml">
{head}</head>
<body data-room="{room}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-header"><div class="wrap mast">
<a class="brand" href="{p}index.html">{NEST_MARK.replace('class="mark"', 'class="mark" width="42" height="42"')}<span><b>{e(SITE['title'])}</b><small>{e(SITE['author'])} · {e(SITE['tagline'])}</small></span></a>
<div class="mast-tools"><button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
<nav class="nav" id="site-nav" aria-label="Main">{navhtml}</nav></div>
</div><div class="meander" aria-hidden="true"></div></header>
<main id="main">
{body}
</main>
<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div><p class="footer-motto">{e(SITE['motto'])}.</p><p>Built to evolve. Written to endure.<br>Books, research and questions by {e(SITE['author'])}.</p></div>
<div><h4>Rooms</h4><ul><li><a href="{p}library/index.html">Library</a></li><li><a href="{p}reading-room/index.html">Reading Room</a></li><li><a href="{p}study/index.html">The Study</a></li><li><a href="{p}archive/index.html">Archive</a></li><li><a href="{p}preservation/index.html">Preservation</a></li></ul></div>
<div><h4>Elsewhere</h4><ul>{links}<li><a href="{p}journal/feed.xml">Journal feed</a></li></ul></div>
</div>
<div class="footer-base"><span>© {dt.date.today().year} {e(SITE['author_full'])}</span><span>v{e(SITE['version'])} · <a href="{p}editions.json">Edition manifest</a></span></div>
</div></footer>
<script src="{p}assets/site.js?v={VER['site.js']}" defer></script>
{scripts}</body>
</html>
"""
    out = ROOT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    PAGES.append(path)


PAGES = []
P1 = '../'


def svg_inline(name, cls):
    s = (ROOT / "assets" / name).read_text(encoding="utf-8")
    s = s.replace("<svg ", f'<svg class="{cls}" aria-hidden="true" ', 1)
    s = re.sub(r'stroke="#[0-9a-fA-F]{6}"', 'stroke="currentColor"', s)
    s = re.sub(r'fill="#716b5c"', 'fill="currentColor"', s)
    s = s.replace('font-family="Georgia"', 'font-family="EB Garamond, Georgia, serif"')
    return s


# ------------------------------------------------------------- journal
def parse_post(fp):
    raw = fp.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", raw, re.S)
    meta, body = {}, raw
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            elif v.lower() in ("true", "false"):
                v = v.lower() == "true"
            else:
                v = v.strip("'\"")
            meta[k.strip()] = v
    slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", fp.stem)
    # Keep TeX away from Markdown, then put it back untouched.
    maths = []

    def keep(mt):
        maths.append(mt.group(0))
        return f"\u0000M{len(maths) - 1}\u0000"
    body = re.sub(r"\$\$.+?\$\$|(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$", keep, body, flags=re.S)
    md = markdown.Markdown(extensions=["toc", "fenced_code", "tables", "footnotes", "attr_list", "smarty"],
                           extension_configs={"toc": {"permalink": False}})
    out = md.convert(body)
    out = re.sub("\u0000M(\\d+)\u0000", lambda mt: html.escape(maths[int(mt.group(1))], quote=False), out)
    return dict(meta=meta, slug=slug, html=out, toc=md.toc_tokens, math=bool(maths),
                date=str(meta.get("date", "1970-01-01")), draft=meta.get("draft", False))


POSTS = sorted([parse_post(f) for f in sorted((C / "journal").glob("*.md"))], key=lambda x: x["date"], reverse=True)
POSTS = [x for x in POSTS if DRAFTS or not x["draft"]]


def build_journal():
    cats = sorted({x["meta"].get("category", "Notes") for x in POSTS})
    items = ""
    for x in POSTS:
        m = x["meta"]
        tags = "".join(f'<span class="pill">{e(t)}</span>' for t in m.get("tags", []))
        terms = " ".join([m.get("title", ""), m.get("summary", ""), " ".join(m.get("tags", []))])
        draft = ' <span class="pill">Draft</span>' if x["draft"] else ""
        items += (f'<article class="journal-item" data-category="{e(m.get("category", "Notes"))}" data-terms="{e(terms)}">'
                  f'<time datetime="{x["date"]}">{fmt_date(x["date"])}</time><div><p class="meta">{e(m.get("category", "Notes"))}{draft}</p>'
                  f'<h2><a href="{x["slug"]}/index.html">{e(m.get("title"))}</a></h2><p>{e(m.get("summary", ""))}</p>'
                  f'<div class="tags">{tags}</div></div></article>')
    if not POSTS:
        listing = ('<div class="center narrow">{olive(P1)}<p class="empty">The first page of the journal is still being written. '
                   'Essays, reading notes and open questions will appear here.</p></div>')
        filters = ""
    else:
        opts = "".join(f"<option>{e(c)}</option>" for c in cats)
        filters = (f'<div class="filters"><label>Search the journal <input type="search" id="journal-search" placeholder="Ideas, titles, tags"></label>'
                   f'<label>Category <select id="journal-category"><option value="">All categories</option>{opts}</select></label>'
                   f'<span class="count" id="journal-count" role="status"></span></div>')
        listing = f'<div class="journal-list">{items}</div><p class="empty center" id="journal-empty" hidden>No entry matches. Try another word.</p>'
    body = f"""<div class="wrap">
<header class="page-head center"><p class="eyebrow">A notebook of inquiry</p><h1>The Journal</h1>
<p class="lede">Essays, reading notes, research and questions left open.</p>{olive(P1)}{epigraph('journal', True, P1)}</header>
<div class="narrow center"><p class="empty" style="font-size:1.25rem">Not every thought needs to become a theorem, a paper or a book. Some deserve a page of their own.</p></div>
{filters}{listing}
</div>"""
    page("journal/index.html", "Journal", body, room="journal", nav="journal",
         desc="The journal of The Inquirer's Nest: essays, reading notes, research and open questions.")
    katex_head = ('<link rel="stylesheet" href="../../assets/katex/katex.min.css">')
    katex_js = ('<script defer src="../../assets/katex/katex.min.js"></script><script defer src="../../assets/katex/auto-render.min.js"></script>'
                '<script>addEventListener("DOMContentLoaded",function(){if(window.renderMathInElement)renderMathInElement(document.querySelector(".prose"),'
                '{delimiters:[{left:"$$",right:"$$",display:true},{left:"$",right:"$",display:false}],throwOnError:false})})</script>')
    for i, x in enumerate(POSTS):
        m = x["meta"]
        toc = ""
        for t in x["toc"]:
            toc += f'<a href="#{t["id"]}">{t["name"]}</a>'
            for c in t.get("children", []):
                toc += f'<a class="l3" href="#{c["id"]}">{c["name"]}</a>'
        newer = POSTS[i - 1] if i > 0 else None
        older = POSTS[i + 1] if i + 1 < len(POSTS) else None
        nav = '<div class="actions" style="justify-content:space-between">'
        nav += f'<a href="../{older["slug"]}/index.html">← {e(older["meta"].get("title"))}</a>' if older else "<span></span>"
        nav += f'<a href="../{newer["slug"]}/index.html">{e(newer["meta"].get("title"))} →</a>' if newer else "<span></span>"
        nav += "</div>"
        tags = "".join(f'<span class="pill">{e(t)}</span>' for t in m.get("tags", []))
        body = f"""<div class="wrap">
<p class="crumbs"><a href="../index.html">← The Journal</a></p>
<header class="post-head"><p class="eyebrow">{e(m.get('category', 'Notes'))} · <time datetime="{x['date']}">{fmt_date(x['date'])}</time></p>
<h1>{e(m.get('title'))}</h1><p class="lede">{e(m.get('summary', ''))}</p><div class="tags" style="justify-content:center">{tags}</div></header>
<div class="post-layout"><aside class="post-margin"><p class="eyebrow">In this entry</p><nav aria-label="Contents">{toc}</nav>
<button type="button" id="journal-focus" aria-pressed="false">Focus mode</button><button type="button" id="journal-print">Print</button></aside>
<article class="prose">{x['html']}<p class="post-end">{olive("../../")}</p></article></div>
<div class="post-after narrow center">{nav}<p style="margin-top:2rem"><a class="arrow" href="../index.html">All journal entries</a></p></div>
</div>"""
        page(f"journal/{x['slug']}/index.html", m.get("title"), body, room="journal", nav="journal",
             desc=m.get("summary"), head=katex_head if x["math"] else "", scripts=katex_js if x["math"] else "")
    # Atom feed
    entries = ""
    for x in POSTS:
        url = SITE["base_url"] + f"journal/{x['slug']}/"
        entries += (f"<entry><title>{e(x['meta'].get('title'))}</title><link href=\"{url}\"/><id>{url}</id>"
                    f"<updated>{x['date']}T00:00:00Z</updated><summary>{e(x['meta'].get('summary', ''))}</summary></entry>")
    updated = POSTS[0]["date"] if POSTS else dt.date.today().isoformat()
    feed = (f'<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>The Journal · {e(SITE["title"])}</title>'
            f'<link href="{SITE["base_url"]}journal/"/><id>{SITE["base_url"]}journal/</id><updated>{updated}T00:00:00Z</updated>'
            f'<author><name>{e(SITE["author"])}</name></author>{entries}</feed>')
    (ROOT / "journal" / "feed.xml").write_text(feed, encoding="utf-8")


# ---------------------------------------------------------------- library
def build_library():
    shelves = ""
    total_eds = len(EDITIONS)
    for subj, color in SUBJECTS.items():
        bs = [b for b in BOOKS if b["subject"] == subj]
        if not bs:
            continue
        cards = "".join(book_card(b, "../") for b in bs)
        shelves += (f'<section class="shelf" data-shelf><div class="shelf-head"><span class="dot" style="--c:{color}"></span><h2>{subj}</h2>'
                    f'<p>{e(SUBJECT_NOTE.get(subj, ""))}</p></div><div class="grid">{cards}</div></section>')
    if CAVE:
        rot = CAVE["series"]["rootOfTrust"]
        cards = "".join(cave_card(b) for b in CAVE["books"])
        cards += (f'<article class="cave cave-book" data-subject="CryptoCave" data-terms="Root of Trust series certificates PKI {e(" ".join(x["title"] for x in rot["parts"]))}">'
                  f'<p class="eyebrow">series · {len(rot["parts"])} parts</p><h3><a href="{e(rot["url"])}">{e(rot["title"])}</a></h3>'
                  f'<p>A research series on certificates and trust on the web.</p></article>')
        n_art = len(CAVE["articles"])
        shelves += (f'<section class="shelf cave-shelf" data-shelf id="cryptocave"><div class="shelf-head"><span class="dot" style="--c:#2f6b3c"></span><h2>CryptoCave</h2>'
                    f'<p>The technical room: {len(CAVE["books"])} books and {n_art} articles, with code you can run.</p></div>'
                    f'<div class="cards">{cards}</div><p class="meta" style="margin-top:1rem">These books are published in CryptoCave and open there. '
                    f'<a class="ext" href="{e(CAVE_URL)}">Enter the cave</a></p></section>')
    opts = "".join(f"<option>{s}</option>" for s in SUBJECTS) + ("<option>CryptoCave</option>" if CAVE else "")
    with_ed = len({x["slug"] for x in EDITIONS})
    body = f"""<div class="wrap">
<header class="page-head"><p class="eyebrow">The collection</p><h1>The Library</h1>
<p class="lede">Living manuscripts, kept through their successive editions.</p>{epigraph('library', prefix=P1)}
<div class="stats"><span><strong>{len(BOOKS)}</strong>books on the shelves</span><span><strong>{with_ed}</strong>open to read</span><span><strong>{total_eds}</strong>catalogued editions</span></div>
<p class="notice">These are working manuscripts. A dated edition is a snapshot of a book that is still growing, not a final scholarly edition.</p></header>
<div class="filters"><label>Search <input id="library-search" type="search" placeholder="A title, a topic, a chapter"></label>
<label>Shelf <select id="library-subject"><option value="">All shelves</option>{opts}</select></label>
<span class="count" id="library-count" role="status"></span></div>
{shelves}<p class="empty center" id="library-empty" hidden>No book matches. Try another word.</p>
</div>"""
    page("library/index.html", "Library", body, room="library", nav="library",
         desc="The library of The Inquirer's Nest: books on mathematics, cryptography, physics and philosophy, with their editions.")

    for b in BOOKS:
        p = "../../"
        eds = editions_of(b["slug"])
        rows = [("Shelf", b["subject"])]
        if b.get("series"):
            rows.append(("Series", b["series"] + (f" · Volume {b['volume']}" if b.get("volume") else "")))
        rows.append(("Author" if len(b["authors"]) == 1 else "Authors", ", ".join(b["authors"])))
        rows.append(("Language", "Greek" if b.get("lang") == "el" else "English"))
        rows.append(("Status", "Working manuscript, edition available" if eds else "In preparation"))
        rows.append(("Editions", str(len(eds))))
        dl = "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in rows)
        atlas = "".join(f'<a class="arrow" href="{p}atlas/{t}/index.html">{e(TERR[t]["name"])}</a>' for t in b["atlas"] if t in TERR)
        if eds:
            x = eds[0]
            reading = (f'<div class="reading-box"><p class="eyebrow">The reading room</p><h2>Read the latest edition</h2>'
                       f'<p>{e(x["summary"])}</p><div class="actions"><a class="button" href="{p}reading-room/{b["slug"]}/{x["version"]}/index.html">Open the edition of {fmt_date(x["date"])}</a>'
                       f'<a class="ext" href="{p}{x["pdf"]}" target="_blank" rel="noopener">PDF</a></div></div>')
        else:
            reading = ('<div class="reading-box"><p class="eyebrow">The reading room</p><h2>Not yet on the reading desk</h2>'
                       '<p>This book is being written. Its first edition will be readable here as soon as it is ready.</p></div>')
        sub = f'<p class="lede"{lang_attr(b)}>{e(b["subtitle"])}</p>' if b.get("subtitle") else ""
        gloss = f'<p class="eyebrow" style="font-style:italic">{e(b["gloss"])}</p>' if b.get("gloss") else ""
        desc = f'<p>{e(b["desc"])}</p>' if b.get("desc") else '<p class="empty">A description will be added as the manuscript takes shape.</p>'
        desc_el = f'<p class="greek-desc" lang="el">{e(b["desc_el"])}</p>' if b.get("desc_el") else ""
        lang_note = ('<p class="notice">This book is written in Greek. An English translation is planned for the future. '
                     f'<a href="{p}about/index.html#greek">Why Greek?</a></p>') if b.get("lang") == "el" else ""
        scope = f'<p class="greek-desc"{lang_attr(b)}>{e(b["scope"])}</p>' if b.get("scope") else ""
        if b.get("chapters"):
            cls = "chapter-list parts" if b.get("chapters_style") == "parts" else "chapter-list"
            label = b.get("chapters_label") or ("Parts" if b.get("chapters_style") == "parts" else "Contents")
            lis = "".join(f"<li{lang_attr(b)}>{e(c)}</li>" for c in b["chapters"])
            contents = f'<section class="section"><p class="eyebrow">{e(label)}</p><h2>What the book covers</h2><ol class="{cls}">{lis}</ol></section>'
        else:
            contents = '<section class="section"><h2>What the book covers</h2><p class="empty">The table of contents will appear with the first edition.</p></section>'
        hist = ""
        for x in eds:
            hist += (f'<article class="release" id="edition-{x["version"]}"><p class="meta">{fmt_date(x["date"])} · <span class="mono">{e(x["version"])}</span></p>'
                     f'<p>{e(x["summary"])}</p><div class="actions" style="margin-top:.5rem"><a class="arrow" href="{p}reading-room/{b["slug"]}/{x["version"]}/index.html">Read this edition</a>'
                     f'<a class="ext" href="{p}{x["pdf"]}" target="_blank" rel="noopener">PDF</a></div></article>')
        hist = hist or '<p class="empty">No edition has been catalogued yet.</p>'
        cite = ""
        if eds:
            x = eds[0]
            cite = (f'<p class="notice">{e(", ".join(b["authors"]))}. <i>{e(b["title"])}{": " + e(b["subtitle"]) if b.get("subtitle") else ""}</i>. '
                    f'Working edition of {fmt_date(x["date"])}. The Inquirer\'s Nest, {x["date"][:4]}.</p>')
        body = f"""<div class="wrap">
<p class="crumbs"><a href="{p}library/index.html">← The Library</a> · {e(b['subject'])}</p>
<div class="book-detail"><aside>{cover(b, p)}<div class="catalogue-card"><p class="eyebrow">Catalogue No. {b['no']:02d}</p><dl>{dl}</dl></div></aside>
<div><p class="eyebrow">{e(b['series'] + (' · Volume ' + b['volume'] if b.get('volume') else '')) if b.get('series') else e(b['subject'])}</p>
<h1{lang_attr(b)}>{e(b['title'])}</h1>{gloss}{sub}{desc}{desc_el}{scope}
{lang_note}
{reading}
<div class="atlas-links"><p class="eyebrow">In the Atlas</p>{atlas}</div>
{contents}
<section class="section"><h2>Editions</h2><p>Each edition is kept as its own record, so that earlier forms of the book stay readable.</p>{hist}</section>
<section class="section"><h2>Citation</h2>{cite or '<p class="empty">Citation details will appear with the first edition.</p>'}<p>Licence and permanent identifiers will be listed here once they are assigned. See the <a href="{p}preservation/index.html">Preservation Room</a>.</p></section>
</div></div></div>"""
        page(f"library/{b['slug']}/index.html", b["title"], body, room="library", nav="library",
             desc=f"{b['title']}" + (f": {b['subtitle']}" if b.get("subtitle") else "") + ". " + (b.get("desc") or ""))


# ------------------------------------------------------------ reading room
def build_reading():
    items = ""
    for b in BOOKS:
        eds = editions_of(b["slug"])
        if eds:
            x = eds[0]
            act = f'<a class="button" href="{b["slug"]}/{x["version"]}/index.html">Read</a> <a class="arrow" href="{b["slug"]}/index.html" style="margin-left:1rem">All editions</a>'
            note = f'<p class="meta">Edition of {fmt_date(x["date"])}</p>'
            cls = "shelf-item"
        else:
            act = f'<a class="arrow" href="../library/{b["slug"]}/index.html">About the book</a>'
            note = '<p class="meta">In preparation</p>'
            cls = "shelf-item waiting"
        items += (f'<article class="{cls}">{cover(b, "../")}<div><p class="eyebrow">{e(b["subject"])}</p><h2{lang_attr(b)}>{e(b["title"])}</h2>'
                  f'{note}{act}</div></article>')
        p = "../../"
        if eds:
            rel = "".join(f'<article class="release"><p class="meta">{fmt_date(x["date"])} · <span class="mono">{e(x["version"])}</span></p><p>{e(x["summary"])}</p>'
                          f'<div class="actions" style="margin-top:.4rem"><a class="button" href="{x["version"]}/index.html">Open this edition</a>'
                          f'<a class="ext" href="{p}{x["pdf"]}" target="_blank" rel="noopener">PDF</a></div></article>' for x in eds)
            lead = f'<a class="button" href="{eds[0]["version"]}/index.html">Read the latest edition</a>'
        else:
            rel = '<p class="empty">Editions will appear here with their dates and notes.</p>'
            lead = '<p class="notice">The desk is ready. No edition of this book has been published yet.</p>'
        body = f"""<div class="wrap"><p class="crumbs"><a href="../index.html">← Reading Room</a> · <a href="{p}library/{b['slug']}/index.html">Catalogue entry</a></p>
<section class="desk"><div>{cover(b, p)}</div><div><p class="eyebrow">Reading desk · {e(b['subject'])}</p><h1{lang_attr(b)}>{e(b['title'])}</h1>
<p class="lede"{lang_attr(b)}>{e(b.get('subtitle') or '')}</p>{lead}</div></section>
<section class="section"><h2>Editions</h2>{rel}</section></div>"""
        page(f"reading-room/{b['slug']}/index.html", f"Read {b['title']}", body, room="reading", nav="library")
        for i, x in enumerate(eds):
            p3 = "../../../"
            opts = "".join(f'<option value="../{y["version"]}/index.html"{" selected" if y is x else ""}>{fmt_date(y["date"])}</option>' for y in eds)
            newer = eds[i - 1] if i > 0 else None
            older = eds[i + 1] if i + 1 < len(eds) else None
            enav = ""
            if newer or older:
                enav = ('<div class="actions" style="justify-content:space-between">'
                        + (f'<a href="../{older["version"]}/index.html">← Earlier edition</a>' if older else "<span></span>")
                        + (f'<a href="../{newer["version"]}/index.html">Later edition →</a>' if newer else "<span></span>") + "</div>")
            body = f"""<div class="wrap"><p class="crumbs"><a href="../index.html">← All editions</a> · {e(b['title'])}</p>
<section><p class="eyebrow">The reading room · {'Latest edition' if i == 0 else 'Earlier edition'}</p><h1{lang_attr(b)} style="font-size:clamp(2.3rem,4.5vw,3.6rem)">{e(b['title'])}</h1>
<div class="reader-tools"><label class="meta" style="margin:0">Edition <select id="edition-select">{opts}</select></label>
<a class="button" href="{p3}{x['pdf']}" target="_blank" rel="noopener">Open PDF ↗</a><a href="{p3}{x['pdf']}" download>Download</a>
<button type="button" id="focus-reader" aria-pressed="false">Focus mode</button></div></section>
<section class="reader-frame"><iframe src="{p3}{x['pdf']}" title="{e(b['title'])}, edition of {fmt_date(x['date'])}" loading="lazy"></iframe></section>
<div class="after-reader"><p class="meta" style="margin-top:.8rem">If the page does not show the book, use Open PDF.</p>
<section class="section"><h2>About this edition</h2><p>{e(x['summary'])}</p>
<p class="meta">Version</p><p class="mono">{e(x['version'])} · {x.get('pages', '')} pages</p>
<p class="meta">SHA-256</p><code class="digest">{e(x['sha256'])}</code>{enav}</section></div></div>"""
            page(f"reading-room/{b['slug']}/{x['version']}/index.html", f"{b['title']} · {fmt_date(x['date'])}", body, room="reading", nav="library")
    body = f"""<div class="wrap"><header class="page-head"><p class="eyebrow">Beside the library</p><h1>The Reading Room</h1>
<p class="lede">Sit down with a book. Choose an edition, read it in the page, or take the PDF with you.</p>{epigraph('reading', prefix=P1)}</header>
<div class="reading-shelf">{items}</div></div>"""
    page("reading-room/index.html", "Reading Room", body, room="reading", nav="library",
         desc="Read the books of The Inquirer's Nest edition by edition, in the browser or as PDF.")


# ------------------------------------------------------------------ atlas
def build_atlas():
    import math
    order = [t["slug"] for t in ATLAS["territories"]]
    cx, cy, R = 300, 268, 185
    pos = {}
    for i, s in enumerate(order):
        a = -math.pi / 2 + i * 2 * math.pi / len(order)
        pos[s] = (round(cx + R * math.cos(a)), round(cy + R * math.sin(a)))
    edges = ""
    for ed in ATLAS["edges"]:
        (x1, y1), (x2, y2) = pos[ed["from"]], pos[ed["to"]]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        qx, qy = mx + (cx - mx) * .18, my + (cy - my) * .18
        edges += (f'<path class="edge" data-from="{ed["from"]}" data-to="{ed["to"]}" d="M{x1} {y1}Q{qx:.0f} {qy:.0f} {x2} {y2}">'
                  f'<title>{e(ed["note"])}</title></path>')
    nodes = ""
    for s in order:
        t = TERR[s]
        x, y = pos[s]
        words = t["name"].replace("The ", "").split(" ")
        half = (len(words) + 1) // 2
        l1, l2 = " ".join(words[:half]), " ".join(words[half:])
        col = FIELD_COLOR[t["field"]]
        txt = f'<text x="{x}" y="{y - 2 if l2 else y + 5}">{e(l1)}</text>' + (f'<text x="{x}" y="{y + 16}">{e(l2)}</text>' if l2 else "")
        nodes += (f'<a href="{s}/index.html" class="node" data-topic="{s}" aria-label="{e(t["name"])}">'
                  f'<circle cx="{x}" cy="{y}" r="60" fill="{col}"/><circle class="halo" cx="{x}" cy="{y}" r="53"/>{txt}</a>')
    compass = ('<g transform="translate(548 488)"><circle class="compass" r="22"/><path class="compass" d="M0-30V30M-30 0H30"/>'
               '<path d="M0-22L4 0 0 22-4 0Z" fill="currentColor" style="color:var(--gold)" opacity=".8"/><text class="compass-t" y="-34">N</text></g>')
    svg = (f'<svg viewBox="0 0 600 540" role="group" aria-label="Map of the territories of inquiry">'
           f'<circle class="ring" cx="{cx}" cy="{cy}" r="250"/><circle class="ring dot" cx="{cx}" cy="{cy}" r="240"/>'
           f'<circle class="ring dot" cx="{cx}" cy="{cy}" r="{R}"/>{edges}'
           f'<circle class="hub" cx="{cx}" cy="{cy}" r="56"/><text class="hub-t" x="{cx}" y="{cy + 3}">The Nest</text>'
           f'<text class="hub-s" x="{cx}" y="{cy + 20}">SEMPER INQUIRERE</text>{nodes}{compass}</svg>')
    legend = "".join(f'<p><span class="dot" style="background:{FIELD_COLOR[f]}"></span>{f}</p>' for f in ("Mathematics", "Cryptography", "Philosophy"))
    cards = ""
    for t in ATLAS["territories"]:
        names = " ".join(BY_SLUG[b]["title"] for b in t["books"] if b in BY_SLUG)
        posts = [x for x in POSTS if t["slug"] in x["meta"].get("atlas", [])]
        cave_n = len([c for c in t.get("cave", []) if c in CAVE_BOOKS])
        cave_meta = f" · {cave_n} in CryptoCave" if cave_n else ""
        cards += (f'<article class="card ruled atlas-card" data-topic="{t["slug"]}" data-field="{t["field"]}" '
                  f'data-terms="{e(t["name"] + " " + t["desc"] + " " + t["field"] + " " + names)}">'
                  f'<p class="meta"><span class="dot" style="background:{FIELD_COLOR[t["field"]]}"></span>{t["field"]} · {len(t["books"])} books{cave_meta} · {len(posts)} journal entries</p>'
                  f'<h3><a href="{t["slug"]}/index.html">{e(t["name"])}</a></h3><p>{e(t["desc"])}</p></article>')
    paths = ('<div class="card atlas-path"><p class="eyebrow">A suggested path</p><h3>From structure to secrecy</h3><ol>'
             + "".join(f'<li><a href="../library/{s}/index.html">{e(BY_SLUG[s]["title"])}</a></li>' for s in ["group-theory", "ring-theory", "field-theory", "elliptic-curves", "cryptobible"])
             + '</ol></div><div class="card atlas-path" style="margin-top:1rem"><p class="eyebrow">A suggested path</p><h3>From wonder to proof</h3><ol>'
             + "".join(f'<li><a href="../library/{s}/index.html"{lang_attr(BY_SLUG[s])}>{e(BY_SLUG[s]["title"])}</a></li>' for s in ["aporia", "atom-to-infinity", "geometries", "zkp-bible"])
             + "</ol></div>")
    body = f"""<div class="wrap"><header class="page-head center"><p class="eyebrow">A cartography of ideas · Plate I</p><h1>The Atlas</h1>
<p class="lede">The threads that connect the library, drawn as a map.</p>{olive(P1)}{epigraph('atlas', True, P1)}</header>
<p class="center narrow" style="color:var(--muted)">A map of relationships, not a hierarchy of knowledge. Choose a territory to see its books, its journal entries and its neighbours.</p>
<div class="filters"><label>Find a territory <input type="search" id="atlas-search" placeholder="Proof, algebra, knowledge"></label>
<label>Field <select id="atlas-field"><option value="">All fields</option><option>Mathematics</option><option>Cryptography</option><option>Philosophy</option></select></label>
<span class="count" id="atlas-count" role="status"></span></div>
<div class="atlas-plate"><div class="atlas-map">{svg}<p class="meta center" style="margin-top:.5rem">Plate I · Choose a circle to enter its territory. Hover a line to read the connection.</p></div>
<aside class="atlas-legend"><p class="eyebrow">Legend</p>{legend}<hr style="margin:1rem 0"><p style="font-size:.95rem;color:var(--muted)">Lines mark connections chosen by the author, not formal implications.</p><a class="arrow" href="#territories">The written index</a></aside></div>
<section class="section" id="territories" style="margin-top:3rem"><div class="section-head"><h2>Territories of inquiry</h2></div>
<div class="cards">{cards}</div><p class="empty" id="atlas-empty" hidden>No territory matches.</p></section>
<section class="section"><h2>Paths through the library</h2>{paths}</section></div>"""
    page("atlas/index.html", "The Atlas", body, room="atlas", nav="atlas",
         desc="The Atlas of The Inquirer's Nest: a map of how mathematics, cryptography and philosophy connect across the library.")
    for t in ATLAS["territories"]:
        p = "../../"
        books = "".join(book_card(BY_SLUG[b], p) for b in t["books"] if b in BY_SLUG)
        posts = [x for x in POSTS if t["slug"] in x["meta"].get("atlas", [])]
        plist = "".join(f'<div class="result"><p class="meta">{fmt_date(x["date"])}</p><h3><a href="{p}journal/{x["slug"]}/index.html">{e(x["meta"].get("title"))}</a></h3></div>' for x in posts) \
            or '<p class="empty">No journal entry is linked to this territory yet.</p>'
        cave_bs = [CAVE_BOOKS[c] for c in t.get("cave", []) if c in CAVE_BOOKS]
        cave_sec = (f'<section class="section"><div class="section-head"><h2>In CryptoCave</h2><a class="ext" href="{e(CAVE_URL)}">The cave</a></div>'
                    f'<p style="color:var(--muted)">The same territory, worked out in code and figures.</p>'
                    f'<div class="cards">{"".join(cave_card(b) for b in cave_bs)}</div></section>') if cave_bs else ""
        neigh = ""
        for ed in ATLAS["edges"]:
            other = ed["to"] if ed["from"] == t["slug"] else ed["from"] if ed["to"] == t["slug"] else None
            if other:
                o = TERR[other]
                neigh += (f'<article class="card"><p class="meta"><span class="dot" style="background:{FIELD_COLOR[o["field"]]}"></span>{o["field"]}</p>'
                          f'<h3><a href="../{other}/index.html">{e(o["name"])}</a></h3><p>{e(ed["note"])}</p></article>')
        body = f"""<div class="wrap"><p class="crumbs"><a href="../index.html">← The Atlas</a> · {t['field']}</p>
<header class="page-head"><p class="eyebrow"><span class="dot" style="background:{FIELD_COLOR[t['field']]}"></span>Territory of inquiry</p><h1>{e(t['name'])}</h1><p class="lede">{e(t['desc'])}</p></header>
<section class="section"><h2>Books</h2><div class="grid">{books}</div></section>
{cave_sec}<section class="section"><h2>Journal entries</h2>{plist}</section>
<section class="section"><h2>Neighbouring territories</h2><div class="cards">{neigh}</div></section></div>"""
        page(f"atlas/{t['slug']}/index.html", t["name"], body, room="atlas", nav="atlas", desc=t["desc"])


# --------------------------------------------------------------- research
STATUS = {"published": "Published", "accepted": "Accepted", "under-review": "Under review",
          "in-revision": "In revision", "in-preparation": "In preparation"}


def paper_html(x):
    venue = f' · <i>{e(x["venue"])}</i>' if x.get("venue") else ""
    links = "".join(f'<a class="ext" href="{e(l["url"])}">{e(l["label"])}</a>' for l in x.get("links", []))
    topics = "".join(f'<span class="pill">{e(t)}</span>' for t in x.get("topics", []))
    return (f'<article class="paper"><span class="year">{x["year"]}</span><div><h3>{e(x["title"])}</h3>'
            f'<p>{e(x["authors"])}{venue}</p><div class="tags"><span class="pill {x["status"]}">{STATUS[x["status"]]}</span>{topics}</div>'
            f'{"<div class=links>" + links + "</div>" if links else ""}</div></article>')


def project_html(x):
    links = "".join(f'<a class="ext" href="{e(l["url"])}">{e(l["label"])}</a>' for l in x.get("links", []))
    cls = "cave" if x.get("dark") else "card ruled"
    return (f'<article class="{cls}"><p class="eyebrow">{e(x["kicker"])}</p><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p>'
            f'{"<div class=links>" + links + "</div>" if links else ""}</article>')


def build_research():
    shown = [x for x in RESEARCH["papers"] if x.get("show")]
    shown.sort(key=lambda x: (x["year"], x["status"] in ("published", "accepted")), reverse=True)
    papers = "".join(paper_html(x) for x in shown) or '<p class="empty">The first papers will be listed here.</p>'
    themes = "".join(f'<article class="card"><h3>{e(t["title"])}</h3><p>{e(t["text"])}</p></article>' for t in RESEARCH["themes"])
    projects = "".join(project_html(x) for x in RESEARCH["projects"])
    body = f"""<div class="wrap"><header class="page-head"><p class="eyebrow">The work behind the pages</p><h1>Research</h1>
<p class="lede">Papers, projects and the questions that drive them.</p>{epigraph('research', prefix=P1)}</header>
<section class="section" id="publications"><div class="section-head"><h2>Publications</h2><span class="meta">Kept separate from the living manuscripts</span></div>{papers}</section>
<section class="section" id="themes"><h2>Lines of inquiry</h2><div class="theme-list">{themes}</div></section>
<section class="section" id="projects"><h2>Projects</h2><div class="cards">{projects}</div></section>
<section class="section"><p>Code and research material live on <a class="ext" href="https://github.com/TasosVoudouris">GitHub</a>. The longer explanations live in the <a href="../library/index.html">Library</a>.</p></section></div>"""
    page("research/index.html", "Research", body, room="research", nav="research",
         desc="Research by Tasos Voudouris: post-quantum PKI, lattices, secret sharing, proof systems and formal verification.")
    for old, anchor in (("projects", "projects"), ("publications", "publications")):
        out = ROOT / old / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f'<!doctype html><meta charset="utf-8"><title>Moved</title><meta http-equiv="refresh" content="0; url=../research/index.html#{anchor}">'
                       f'<link rel="canonical" href="../research/index.html#{anchor}"><p>This page has moved to <a href="../research/index.html#{anchor}">Research</a>.</p>', encoding="utf-8")


# ------------------------------------------------------------ about, study
def desk_items(items, prefix):
    out = ""
    for x in items:
        title = e(x["title"])
        if x.get("url"):
            u = link(x["url"], prefix)
            title = f'<a href="{e(u)}"{" class=ext" if ext(u) else ""}>{title}</a>'
        out += f'<li class="card"><h3 style="font-size:1.3rem">{title}</h3><p>{e(x.get("text", ""))}</p></li>'
    return out


def build_about():
    bio = "".join(f"<p>{e(x)}</p>" for x in SITE["bio"])
    fields = "".join(f'<article class="card ruled"><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p></article>' for x in SITE["fields"])
    links = "".join(f'<a class="ext" href="{x["url"]}">{e(x["label"])}</a>' for x in SITE["links"])
    body = f"""<div class="wrap"><section class="portrait"><div><p class="eyebrow">The person behind the pages</p><h1>{e(SITE['author'])}</h1>
<p class="roles">{' · '.join(SITE['roles'])}</p>{epigraph('about', prefix=P1)}{bio}<div class="actions">{links}<a class="arrow" href="../study/index.html">What I am working on now</a></div></div>
<img class="hero-art" src="../assets/art/study.svg" alt="An engraved medallion: the owl of Athena on a stack of books, beside an oil lamp" width="400" height="400"></section>
<section class="section"><h2>Fields of inquiry</h2><div class="cards">{fields}</div></section>
<section class="section split"><div><h2>Why a nest?</h2><p>A nest is where something is kept while it grows. That is the whole idea of this place: to keep the books while they are still being written, the ideas while they are still changing, and the questions that lead to new ones.</p>
<p>Knowledge is not a destination. It is a conversation that goes on.</p></div>
<div class="card ruled"><p class="eyebrow">Find the work</p><ul style="padding-left:1.1rem;margin:0"><li><a href="../library/index.html">The Library</a>, the books</li><li><a href="../research/index.html">Research</a>, papers and projects</li><li><a href="../journal/index.html">The Journal</a>, notes along the way</li><li><a class="ext" href="https://tasosvoudouris.github.io/">CryptoCave</a>, cryptography in depth</li></ul></div></section>
<section class="section split" id="greek"><div><p class="eyebrow">On the quotations</p><h2>Why Ancient Greek?</h2>
<p>Every room of the Nest opens with a line of Ancient Greek. I use these quotations because I love this language. After a certain point in your reading, you discover something magical in Ancient Greek: a single word can hold a whole thought, and a short sentence can stay with you for years.</p>
<p>Each quotation is given in the original, with the name of the person who said or wrote it beside it. The English translation follows below.</p>
{epigraph('home', prefix=None)}</div>
<div class="card ruled"><p class="eyebrow">A note on language</p><h3>Books in Greek</h3><p>My philosophical books are all written in Greek: <a href="../library/aporia/index.html" lang="el">Απορία</a>, <a href="../library/unknown/index.html" lang="el">Η γοητεία του Αγνώστου</a> and <a href="../library/atom-to-infinity/index.html" lang="el">Από το Άτομο στο Άπειρο</a>. In the future I will try to translate them into English, so that more readers can walk through them with me.</p></div></section></div>"""
    page("about/index.html", "About", body, room="about", nav="about",
         desc=f"About {SITE['author']}: cryptography researcher and writer on mathematics and philosophy.")

    def sec(title, items, note):
        if not items:
            return ""
        return f'<section class="section"><h2>{title}</h2><p style="color:var(--muted)">{note}</p><ul class="desk-list">{desk_items(items, "../")}</ul></section>'
    qs = ""
    if NOW.get("questions"):
        qs = '<section class="section"><h2>Questions in the margins</h2><ol class="chapter-list">' + "".join(f"<li>{e(q)}</li>" for q in NOW["questions"]) + "</ol></section>"
    body = f"""<div class="wrap"><section class="portrait"><div><p class="eyebrow">A desk beside the library</p><h1>The Study</h1>
<p class="lede">What is being written, read and wondered about right now.</p>{epigraph('study', prefix=P1)}<p class="meta">Last updated {fmt_date(NOW['updated'])}</p></div>
<img class="hero-art" src="../assets/art/study.svg" alt="An engraved medallion: the owl of Athena on a stack of books, beside an oil lamp" width="400" height="400"></section>
{sec('On the writing desk', NOW.get('writing'), 'Books and chapters in progress.')}
{sec('On the research desk', NOW.get('research'), 'Papers and projects under way.')}
{sec('On the reading table', NOW.get('reading'), 'Books and papers I am reading.')}
{qs}
<p class="actions"><a class="arrow" href="../journal/index.html">The Journal</a><a class="arrow" href="../atlas/index.html">Follow a path through the Atlas</a></p></div>"""
    page("study/index.html", "The Study", body, room="study", nav="about", desc="What Tasos Voudouris is writing, researching and reading right now.")


# ------------------------------------------------------------------ home
def build_home():
    featured = [b for b in BOOKS if editions_of(b["slug"])][:4]
    shelf = "".join(book_card(b, "") for b in featured)
    now = "".join(f'<li><b>{e(x["title"])}</b><span>{e(x["text"])}</span></li>' for x in (NOW.get("writing", []) + NOW.get("research", []))[:4])
    shown = [x for x in RESEARCH["papers"] if x.get("show")]
    latest_paper = paper_html(shown[0]) if shown else ""
    if POSTS:
        x = POSTS[0]
        journal = (f'<p class="meta">{fmt_date(x["date"])}</p><h3 style="font-size:1.9rem"><a href="journal/{x["slug"]}/index.html">{e(x["meta"].get("title"))}</a></h3>'
                   f'<p>{e(x["meta"].get("summary", ""))}</p><a class="arrow" href="journal/index.html">The Journal</a>')
    else:
        journal = ('<p class="empty">The first entry is being written: essays, reading notes and questions that do not fit in a paper.</p>'
                   '<a class="arrow" href="journal/index.html">Visit the Journal</a>')
    cave = next((x for x in RESEARCH["projects"] if x.get("dark")), None)
    cave_html = ""
    if cave:
        count = (f'<p class="meta cave-count">{len(CAVE["books"])} books · {len(CAVE["articles"])} articles · '
                 f'{len(CAVE["series"]["rootOfTrust"]["parts"])}-part Root of Trust series</p>') if CAVE else ""
        latest = (f'<p class="eyebrow" style="margin-top:1.2rem">Lately in the cave</p>{cave_latest(3)}') if CAVE else ""
        cave_html = (f'<article class="cave"><p class="eyebrow">{e(cave["kicker"])}</p><h2>{e(cave["title"])}</h2><p>{e(cave["text"])}</p>'
                     f'{count}{latest}<div class="actions"><a class="ext" href="{e(CAVE_URL)}">Enter the cave</a>'
                     f'{"<a class=arrow href=library/index.html#cryptocave>Its shelf in the Library</a>" if CAVE else ""}</div></article>')
    body = f"""<div class="wrap">
<section class="hero"><div><p class="eyebrow">Books · Research · Philosophy</p><h1>A home for<br><em>unfinished</em><br>thoughts.</h1>
<p class="who">{e(SITE['intro'])}</p><p class="signature">{e(SITE['author'])}</p>
<div class="actions"><a class="button" href="library/index.html">Enter the library</a><a class="arrow" href="about/index.html">About me</a><a class="arrow" href="research/index.html">Research</a></div></div>
<img class="hero-art" src="assets/art/nest.svg" alt="An engraved medallion: an olive sprout growing from a woven nest, inside an olive wreath" width="400" height="400"></section>
<div class="center">{epigraph('home', True, '')}</div>
<section class="section"><div class="section-head"><h2>From the Library</h2><a class="arrow" href="library/index.html">All {len(BOOKS)} books</a></div>
<p style="color:var(--muted);max-width:40rem">Books that grow, questions that remain. These four can be read now; the others are on their way.</p>
<div class="grid">{shelf}</div></section>
<section class="section split"><div><p class="eyebrow">On the desk</p><h2>What I am working on</h2><div class="now-panel"><ul>{now}</ul></div>
<p style="margin-top:1rem"><a class="arrow" href="study/index.html">The Study</a></p></div>
<div><p class="eyebrow">Latest in research</p><h2>Publications</h2>{latest_paper}<p style="margin-top:1rem"><a class="arrow" href="research/index.html">Papers, projects and lines of inquiry</a></p></div></section>
<section class="section split"><div><p class="eyebrow">From the Journal</p><h2>Notes along the way</h2>{journal}</div>
<div>{cave_html}</div></section>
<section class="section"><div class="section-head"><h2>The rooms of the house</h2><span class="meta">Each room has its own paper and its own line of Ancient Greek</span></div>
<div class="rooms">
<a class="room" href="library/index.html"><img src="assets/art/column.svg" alt=""><span class="eyebrow">Ψυχῆς ἰατρεῖον</span><h3>The Library</h3><p>Books on mathematics, cryptography, physics and philosophy.</p></a>
<a class="room" href="reading-room/index.html"><img src="assets/art/owl.svg" alt=""><span class="eyebrow">Θαυμάζειν</span><h3>The Reading Room</h3><p>Every edition, readable in the page.</p></a>
<a class="room" href="journal/index.html"><img src="assets/art/quill.svg" alt=""><span class="eyebrow">Ἐξέτασις</span><h3>The Journal</h3><p>Essays, notes and open questions.</p></a>
<a class="room" href="atlas/index.html"><img src="assets/art/armillary.svg" alt=""><span class="eyebrow">Γεωμετρία</span><h3>The Atlas</h3><p>A map of how the ideas connect.</p></a>
<a class="room" href="lexicon/index.html"><img src="assets/art/scroll.svg" alt=""><span class="eyebrow">Λεξικόν</span><h3>The Lexicon</h3><p>The words we use, and the Greek they came from.</p></a>
<a class="room" href="research/index.html"><img src="assets/art/euclid.svg" alt=""><span class="eyebrow">Φύσις κρύπτεσθαι φιλεῖ</span><h3>Research</h3><p>Papers, projects and lines of inquiry.</p></a>
</div></section>
<section class="closing">{olive('')}<h2>Knowledge is never finished.</h2><p class="lede">Neither are the books we write, the questions we ask, or the ideas we live by.</p></section>
</div>"""
    page("index.html", None, body, room="home", nav=None)


# ---------------------------------------------------------------- lexicon
def cave_matches(x, limit=3):
    """CryptoCave articles for a lexicon entry: keyword in the title first, then in the tags."""
    if not CAVE or not x.get("cave"):
        return []
    pats = [re.compile(r"(?<![A-Za-z])" + re.escape(k) + r"s?(?![a-z])", re.I) for k in x["cave"]]
    in_title = [a for a in CAVE["articles"] if any(p.search(a["title"]) for p in pats)]
    in_tags = [a for a in CAVE["articles"] if a not in in_title and any(p.search(" ".join(a["tags"])) for p in pats)]
    # reading order: the article that introduces a term comes before the ones that use it
    key = lambda a: a.get("order", 0)
    return (sorted(in_title, key=key) + sorted(in_tags, key=key))[:limit]


def cave_named(x):
    """Articles a lexicon entry names by link (cave_urls), when no keyword finds them; Root of Trust parts included."""
    if not CAVE:
        return []
    by_url = {a["url"]: a["title"] for a in CAVE["articles"]}
    by_url.update({r["url"]: f'Root of Trust {r["part"]:02d}: {r["title"]}' for r in CAVE["series"]["rootOfTrust"]["parts"]})
    for u in x.get("cave_urls", []):
        assert u in by_url, f"lexicon: {x['slug']} links {u}, which is not in the CryptoCave catalog"
    return [(u, by_url[u]) for u in x.get("cave_urls", [])]


def build_lexicon():
    entries = sorted(LEXICON["entries"], key=lambda x: x["term"].lower().replace("ē", "e"))
    by = {x["slug"]: x for x in entries}
    for x in entries:
        for s in x.get("see", []):
            assert s in by, f"lexicon: {x['slug']} sees unknown {s}"
        for b in x.get("books", []):
            assert b in BY_SLUG, f"lexicon: {x['slug']} names unknown book {b}"
    letters = []
    out = ""
    cur = None
    titles = {b["slug"]: b["title"] for b in CAVE["books"]} if CAVE else {}
    for x in entries:
        L = x["term"][0].upper()
        if L != cur:
            if cur:
                out += "</div></section>"
            cur = L
            letters.append(L)
            out += f'<section class="lex-letter" id="letter-{L}" data-letter><h2 class="lex-L">{L}</h2><div>'
        if x.get("el"):
            root = (f'<p class="lex-root"><span class="gr" lang="grc">{e(x["el"])}</span>'
                    f'<span class="lex-tr">{e(x["tr"])}</span><span class="lex-gloss">{e(x["root"])}</span></p>')
        elif x.get("origin"):
            root = f'<p class="lex-root lex-origin">{e(x["origin"])}</p>'
        else:
            root = ""
        links = []
        for b in x.get("books", []):
            links.append(f'<a href="../library/{b}/index.html"{lang_attr(BY_SLUG[b])}>{e(BY_SLUG[b]["title"])}</a>')
        lib = f'<p class="lex-links"><span>In the Library</span>{" · ".join(links)}</p>' if links else ""
        cl = [f'<a href="{e(CAVE_BOOKS[b]["url"])}">Book {e(CAVE_BOOKS[b]["num"])}: {e(CAVE_BOOKS[b]["title"])}</a>' for b in x.get("cave_books", []) if b in CAVE_BOOKS]
        cl += [f'<a href="{e(a["url"])}" title="{e(titles.get(a["book"], ""))}">{e(a["title"])}</a>' for a in cave_matches(x)]
        cl += [f'<a href="{e(u)}">{e(t)}</a>' for u, t in cave_named(x)]
        cave = f'<p class="lex-links lex-cave"><span>In CryptoCave</span>{" · ".join(cl)}</p>' if cl else ""
        see = " · ".join(f'<a href="#{s}">{e(by[s]["term"])}</a>' for s in x.get("see", []))
        see = f'<p class="lex-links lex-see"><span>See also</span>{see}</p>' if see else ""
        terms = " ".join([x["term"], x.get("el", ""), x.get("tr", ""), x.get("root", ""), x["def"], x["field"]])
        out += (f'<article class="lex-entry" id="{x["slug"]}" data-field="{x["field"]}" data-terms="{e(terms)}">'
                f'<h3><a class="lex-anchor" href="#{x["slug"]}">{e(x["term"])}</a><span class="dot" style="background:{FIELD_COLOR[x["field"]]}" title="{x["field"]}"></span></h3>'
                f'{root}<p class="lex-def">{e(x["def"])}</p>{lib}{cave}{see}</article>')
    out += "</div></section>"
    az = "".join(f'<a href="#letter-{L}">{L}</a>' for L in letters)
    n_gr = sum(1 for x in entries if x.get("el"))
    body = f"""<div class="wrap"><header class="page-head"><p class="eyebrow">Words and their roots</p><h1 lang="grc">Λεξικόν</h1>
<p class="lede">The Lexicon of the Nest.</p>{epigraph('lexicon', prefix=P1)}
<p class="narrow" style="color:var(--muted)">{e(LEXICON['intro'])}</p>
<div class="stats"><span><strong>{len(entries)}</strong>words</span><span><strong>{n_gr}</strong>with Greek roots</span><span><strong>{sum(1 for x in entries if x['field'] == 'Philosophy')}</strong>from philosophy</span></div></header>
<div class="filters"><label>Find a word <input id="lexicon-search" type="search" placeholder="hidden, measure, κρυπτός, lattice"></label>
<label>Field <select id="lexicon-field"><option value="">All fields</option><option>Cryptography</option><option>Mathematics</option><option>Philosophy</option></select></label>
<span class="count" id="lexicon-count" role="status"></span></div>
<nav class="lex-az" aria-label="Letters">{az}</nav>
<div class="lexicon">{out}<p class="empty center" id="lexicon-empty" hidden>No word matches. Try its Greek root, or a plainer word.</p></div></div>"""
    page("lexicon/index.html", "Lexicon", body, room="library", nav="lexicon",
         desc="The Lexicon of The Inquirer's Nest: the words of cryptography, mathematics and philosophy, with their Greek roots and links to the books and CryptoCave.")


# ------------------------------------------------------- archive & co.
def build_archive():
    events = [(x["date"], "Edition", f'{x["book"]}', f'reading-room/{x["slug"]}/{x["version"]}/index.html', x["summary"]) for x in EDITIONS]
    events += [(x["date"], "Journal", x["meta"].get("title"), f'journal/{x["slug"]}/index.html', x["meta"].get("summary", "")) for x in POSTS]
    events.sort(key=lambda z: z[0], reverse=True)
    lis = "".join(f'<li><p class="meta">{fmt_date(d)} · {k}</p><h3><a href="../{u}">{e(t)}</a></h3><p style="color:var(--muted);font-size:1.02rem">{e(s)}</p></li>' for d, k, t, u, s in events)
    body = f"""<div class="wrap"><header class="page-head"><p class="eyebrow">A chronological record</p><h1>The Archive</h1>
<p class="lede">Everything written, revised and published here, in the order it happened.</p>{epigraph('archive', prefix=P1)}</header>
<ol class="timeline">{lis}</ol></div>"""
    page("archive/index.html", "Archive", body, room="study", nav=None, desc="A chronological record of the editions and journal entries of The Inquirer's Nest.")


def build_preservation():
    rows = ""
    for x in sorted(EDITIONS, key=lambda z: z["date"], reverse=True):
        f = ROOT / x["pdf"]
        status = x.get("checksumStatus", "")
        if f.exists():
            ok = hashlib.sha256(f.read_bytes()).hexdigest() == x["sha256"]
            status = "Verified against the published file at build time" if ok else "Mismatch: the published file differs from the recorded digest"
            if not ok:
                print(f"WARNING: SHA-256 mismatch for {x['pdf']}")
        rows += (f'<article class="release"><h3><a href="../reading-room/{x["slug"]}/{x["version"]}/index.html">{e(x["book"])}</a></h3>'
                 f'<p class="meta">{fmt_date(x["date"])} · <span class="mono">{e(x["version"])}</span> · {e(x.get("license") or "Licence not yet chosen")}</p>'
                 f'<p style="color:var(--muted);font-size:1rem;margin:0">{e(status)}</p><code class="digest">{e(x["sha256"])}</code></article>')
    body = f"""<div class="wrap"><header class="page-head"><p class="eyebrow">For those who come after</p><h1>The Preservation Room</h1>
<p class="lede">Built to evolve. Written to endure.</p>{epigraph('preservation', prefix=P1)}</header>
<div class="plate">{olive(P1)}<h2>Every edition deserves a record.</h2><p style="max-width:36rem;margin:0 auto">A book is not only its latest version. Its earlier forms keep the history of the inquiry.</p></div>
<section class="section"><h2>Three independent paths</h2><div class="cards">
<article class="card"><p class="eyebrow">I</p><h3>Source</h3><p>Git repositories, tagged releases, the editable manuscripts and their figures.</p></article>
<article class="card"><p class="eyebrow">II</p><h3>Archival record</h3><p>Selected editions deposited in an independent archive such as Zenodo, each with its own DOI.</p></article>
<article class="card"><p class="eyebrow">III</p><h3>Independent copies</h3><p>Offline copies of the website, the PDFs, the metadata and the source archives.</p></article></div></section>
<section class="section"><div class="section-head"><h2>Register of editions</h2><a class="button ghost" href="../editions.json" download>Download the manifest</a></div>
<p>{len(EDITIONS)} recorded editions. Each PDF carries a SHA-256 digest; the build checks it against the published file.</p>{rows}</section>
<section class="section"><h2>A note on endurance</h2><p>No platform guarantees permanent access. Independent copies, open formats, explicit licences and periodic integrity checks are what keep a work alive.</p></section></div>"""
    page("preservation/index.html", "Preservation", body, room="study", nav=None, desc="How the editions of The Inquirer's Nest are recorded and preserved.")


def build_discover():
    items = []
    for b in BOOKS:
        items.append(("Book", b["title"], f'library/{b["slug"]}/index.html', b.get("desc") or b.get("subtitle") or "", search_terms(b), b.get("lang")))
    for x in POSTS:
        items.append(("Journal", x["meta"].get("title"), f'journal/{x["slug"]}/index.html', x["meta"].get("summary", ""),
                      " ".join([x["meta"].get("title", ""), x["meta"].get("summary", ""), " ".join(x["meta"].get("tags", [])), re.sub("<[^>]+>", " ", x["html"])]), None))
    for x in RESEARCH["papers"]:
        if x.get("show"):
            items.append(("Research", x["title"], "research/index.html#publications", f'{x["authors"]} · {x.get("venue", "")}', x["title"] + " " + " ".join(x.get("topics", [])), None))
    for t in RESEARCH["themes"]:
        items.append(("Research", t["title"], "research/index.html#themes", t["text"], t["title"] + " " + t["text"], None))
    for x in LEXICON["entries"]:
        items.append(("Lexicon", x["term"], f'lexicon/index.html#{x["slug"]}', x["def"],
                      " ".join([x["term"], x.get("el", ""), x.get("tr", ""), x.get("root", ""), x["def"]]), None))
    for t in ATLAS["territories"]:
        items.append(("Atlas", t["name"], f'atlas/{t["slug"]}/index.html', t["desc"], t["name"] + " " + t["desc"], None))
    if CAVE:
        titles = {b["slug"]: b["title"] for b in CAVE["books"]}
        for b in CAVE["books"]:
            items.append(("CryptoCave", b["title"], b["url"], f'Book {b["num"]} · {b["tagline"]}', b["title"] + " " + b["tagline"] + " " + b["description"], None))
        for x in CAVE["series"]["rootOfTrust"]["parts"]:
            items.append(("CryptoCave", f'Root of Trust {x["part"]:02d}: {x["title"]}', x["url"], x["description"], x["title"] + " " + x["description"] + " Root of Trust", None))
        for a in CAVE["articles"]:
            items.append(("CryptoCave", a["title"], a["url"], f'{titles.get(a["book"], "")} · {a["chapter"]}',
                          " ".join([a["title"], a["description"], a["chapter"], titles.get(a["book"], ""), " ".join(a["tags"])]), None))
    for x in EDITIONS:
        items.append(("Edition", f'{x["book"]}, {fmt_date(x["date"])}', f'reading-room/{x["slug"]}/{x["version"]}/index.html', x["summary"], x["book"] + " " + x["summary"], None))
    rooms = [("About", "about/index.html", "Who writes here, and why."), ("The Study", "study/index.html", "Work in progress."),
             ("Reading Room", "reading-room/index.html", "Read the books edition by edition."), ("Archive", "archive/index.html", "Everything, in order."),
             ("Preservation", "preservation/index.html", "How the editions are kept.")]
    for t, u, d in rooms:
        items.append(("Room", t, u, d, t + " " + d, None))
    kinds = []
    for k in [i[0] for i in items]:
        if k not in kinds:
            kinds.append(k)
    lst = "".join(f'<article class="result" data-kind="{k}" data-terms="{e(terms)}"><p class="meta">{k}</p><h3><a href="{u if u.startswith("http") else "../" + u}"{" lang=el" if lang == "el" else ""}>{e(t)}</a></h3><p>{e(d)}</p></article>'
                  for k, t, u, d, terms, lang in items)
    opts = "".join(f"<option>{k}</option>" for k in kinds)
    body = f"""<div class="wrap"><header class="page-head"><p class="eyebrow">The catalogue of ideas</p><h1>Search the Nest</h1>
<p class="lede">Across the books, the journal, the research, the atlas, the editions{" and every article in CryptoCave" if CAVE else ""}.</p>{epigraph('discover', prefix=P1)}</header>
<div class="filters"><label>Search <input id="discover-search" type="search" placeholder="algebra, proof, Galois, απορία" autofocus></label>
<label>Kind <select id="discover-kind"><option value="">Everything</option>{opts}</select></label><span class="count" id="discover-count" role="status"></span></div>
<div class="discovery">{lst}<p class="empty" id="discover-empty" hidden>Nothing matches yet. Try a broader word.</p></div></div>"""
    page("discover/index.html", "Search", body, room="study", nav="discover", desc="Search The Inquirer's Nest.")


def build_404():
    base = re.sub(r"^https?://[^/]+", "", SITE["base_url"])
    body = f"""<div class="wrap"><header class="page-head center"><p class="eyebrow">Error 404</p><h1>Ἀπορία</h1>
<p class="lede">This path leads nowhere. Which is, at least, an honest place to begin.</p>{olive('')}
<div class="actions" style="justify-content:center"><a class="button" href="index.html">Return to the Nest</a><a class="arrow" href="discover/index.html">Search</a></div></header></div>"""
    page("404.html", "Page not found", body, room="study")
    f = ROOT / "404.html"
    f.write_text(f.read_text(encoding="utf-8").replace("<head>", f'<head>\n<base href="{base}">', 1), encoding="utf-8")


# ------------------------------------------------------------------- main
def check_links():
    bad = 0
    for path in PAGES:
        if path == "404.html":
            continue
        src = (ROOT / path).read_text(encoding="utf-8")
        for u in re.findall(r'(?:href|src)="([^"#?]+)', src):
            if re.match(r"^[a-z]+:", u):
                continue
            target = (ROOT / path).parent / u
            if not target.exists():
                bad += 1
                print(f"Broken link in {path}: {u}")
    return bad


def main():
    for g in GENERATED:
        t = ROOT / g
        if t.is_dir():
            shutil.rmtree(t)
        elif t.exists():
            t.unlink()
    shutil.copy(C / "editions.json", ROOT / "editions.json")
    build_journal()
    build_library()
    build_reading()
    build_atlas()
    build_research()
    build_about()
    build_home()
    build_archive()
    build_preservation()
    build_lexicon()
    build_discover()
    build_404()
    bad = check_links()
    print(f"Built {len(PAGES)} pages, {len(POSTS)} journal entries{' (drafts included)' if DRAFTS else ''}. Broken links: {bad}.")


if __name__ == "__main__":
    main()
