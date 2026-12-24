# The Inquirer's Nest

Personal site of Tasos Voudouris: books, research, a journal, and CryptoCave as a companion room.
Static site for GitHub Pages (branch `main`, folder `/`).

## How it is built

The pages are generated. Do not edit the HTML by hand: edit `content/`, then run

    pip install markdown        # once
    python3 tools/build.py      # writes every page
    python3 tools/build.py --drafts   # same, but also shows draft journal posts (for previewing only)

The build also checks every internal link and verifies the SHA-256 of each PDF in `content/editions.json`.

| To change            | Edit                                   |
|----------------------|----------------------------------------|
| A journal post       | `content/journal/YYYY-MM-DD-slug.md`   |
| Books on the shelves | `content/books.json`                   |
| A new PDF edition    | `assets/pdfs/` + `content/editions.json` |
| Papers and projects  | `content/research.json` (`"show": true` to publish a paper) |
| What you work on now | `content/now.json`                     |
| Bio, links, intro    | `content/site.json`                    |
| Atlas map            | `content/atlas.json`                   |
| Look and feel        | `assets/style.css`                     |

Journal posts are Markdown with a small header (title, date, category, tags, summary, optional `atlas: [proofs]`, `draft: true`).
Maths between `$...$` or `$$...$$` is rendered with KaTeX. Fonts and KaTeX are self-hosted in `assets/`.
`404.html` assumes the site lives at `/inquirers-nest/`; change `base_url` in `content/site.json` if the address changes.

## Illustrations

The engravings in `assets/art/` (the nest and owl medallions, the room watermarks, the olive rule and the Greek meander) are drawn by `tools/art.py`. Run `python3 tools/art.py` to redraw them after changing it.

## CryptoCave inside the Nest (v1.2)

CryptoCave publishes a small index of itself at `https://tasosvoudouris.github.io/catalog.json`
(books, the Root of Trust series, and every article with its date, tags and link).
The Nest uses it in four places: the CryptoCave shelf in the Library, the "Lately in the cave" list on the home page,
the "In CryptoCave" section of each Atlas territory, and Search.

To refresh after CryptoCave publishes something new:

    python3 tools/sync_cave.py      # writes content/cryptocave.json
    python3 tools/build.py

The home page also reads the live catalog in the browser, so its "Lately in the cave" list stays current between rebuilds.
Which CryptoCave books belong to which Atlas territory is set by the `cave` list of each territory in `content/atlas.json`.
Without `content/cryptocave.json` the Nest still builds, just without these sections.

## The Lexicon (v1.3)

`content/lexicon.json` holds the words, one entry each:

- `term`, `field` (Cryptography, Mathematics or Philosophy) and `def` (what the word means here)
- `el`, `tr`, `root`: the Greek source, its transliteration and its literal meaning; or `origin` for a word that is not Greek
- `books`: Library books; `cave_books`: CryptoCave books; `see`: other entries
- `cave`: keywords; the build links the first CryptoCave articles, in reading order, whose title (then tags) contain one
- `cave_urls`: CryptoCave articles or Root of Trust parts to link by address, when no keyword finds them

The build stops with a message if an entry points to a book, entry or CryptoCave address that does not exist.
The page is `lexicon/`; every word is also in Search.

## The two series (v1.4)

Every book now carries its series cover: *The Algebra Tour* (English) or *Περιπλανήσεις* (Greek).
The covers in `assets/covers/` are rendered from the books' own LaTeX style (`series/covers.py` in the Mathematical-Bibles repository), so the Nest and the PDFs always show the same cover.
`series` and `volume` in `content/books.json` follow that repository's `series/books.py`.

The editions of 24 December 2026 (`series-2026-12-24`) are the first in the series style, one for each of the twelve books with a source.
Their contents lists come from each book's table of contents. Image-heavy PDFs are recompressed for the web.
