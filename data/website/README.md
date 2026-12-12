# Perazim website resource collections
This folder is for the church website. It does not feed the Android installer. The static generator creates accessible category sections and answer cards from the JSON, while the optional browser filters remain local to the page.

- **Hymns:** historical English lyrics tie to the exact edition and a source link. The Isaac Watts entries use the London 1818 C. Corrall edition identified in the Project Gutenberg transcription. Reference-only entries never include lyrics; Kiswahili translations without verified historical text and rights are indexed as source links rather than republished. No accompaniment, recording, score, or chord arrangement is licensed by adding a lyric.
- **Bible riddles:** new original Perazim editorial content with Scripture references and explanations. The oldest eight retain their original IDs and received reference/copy corrections. References are for reading, not permission to republish translations.
- **Christian jokes:** original, clean, website-only Perazim content, not a copy of a competitor's collection.
- **Category art:** independent original illustrations with an exact derivative hash in category-art-sources.json. Social-preview covers are formed from the corresponding original category images.

Editorial benchmarking (individual articles, not site-wide totals): Parade lists 57 Bible riddles and 45 Christian jokes; RiddleTrove lists 120 Bible riddles; Daily Strength in Prayer lists 150 Christian jokes. These references establish scale, not licensing or material to copy. Do not add an unverified transcription, an automatically scraped anthology, or many near-duplicate items just to meet a number.

Full lyric entries generate individually titled, canonical HTML pages under `hymns/`. Catalog-only entries stay in the searchable library and have no separate thin pages. Keep public slugs stable; when changing a song’s title, pin its former slug in the JSON. Aliases improve local search without creating duplicate pages. Use `python3 scripts/build_data.py` then `python3 scripts/sync_site.py` after an editorial change.

December 12 expansion: selected familiar hymns by comparing the first-line index of the 1892 [Otterbein Hymnal](https://www.gutenberg.org/ebooks/16455) with [Hymnary’s frequently published texts](https://www.hymnary.org/browse/popular/texts). The historical words come from the cited edition, not the benchmark site. For example, the 1892 Amazing Grace text on the site has four stanzas and does not include the later “ten thousand years” stanza. Edition variations should be kept explicit. Copyright-controlled modern versions should be linked to the publisher or rights holder instead of copied; see the [Stuart Hine Trust](https://howgreatthouartofficial.com/) for the familiar English version of How Great Thou Art.

Four Kiswahili hymns were transcribed and checked against printed pages 3–7 in the 1925 London edition of [Nyimbo Za Kanuni](https://mammana.org/bcp/kiswahili1925/). The translator is uncredited in that edition and the original spelling is retained. These are different from the catalogue-only modern translations and do not grant rights to later editions.

The scale-up keeps complete texts on their own lyric pages. Hymn collection cards show opening lines and the complete-text link rather than repeating entire texts in the catalogue. To preserve the site's full-word search without increasing initial page size, the browser loads the versioned public hymn data only when a visitor types a search, then matches against lyrics locally; it never sends the search phrase to a service. The 1892 Otterbein expansion preserves each selected hymn’s complete contiguous lines and stanza order and checks its lead against the edition’s first-line index. Do not count a catalogue-only listing or a separate Sankey index row as a complete lyric.

The scale-up also includes a separate 1870 Cincinnati edition of [The Christian Hymn Book](https://www.gutenberg.org/ebooks/46041). Selections were checked against the edition’s first-line index and preserved as complete contiguous texts; texts with unresolved authorship or overlapping stanzas were not used as new unique additions. Additional historical Kiswahili sources are the exact 1925 *Nyimbo Za Kanuni* pages credited per song; three entries were held back for editorial fit.

The 15 separately ranked [most popular hymn texts](https://hymnary.org/browse/popular/texts) have a recorded outcome in the Perazim catalog. Frequently requested songs with an available verified older text are published in the specific named edition; Great Is Thy Faithfulness and The Old Rugged Cross are catalog source links only pending any broader redistribution clearance. Three historical text additions were cross-checked with the Presbyterian Hymnal’s 1911 revision no. 173, the 1909 Hampton Institute book p. 174, and the 1897 Songs for Young People no. 34, including its chorus continuation on the next page.

For the riddle game, put reviewed short answers, alternate wordings and Bible-edition spellings in `riddle-answer-aliases.json`. The game checks exact normalized answers, not arbitrary keywords. Raw guesses stay in memory only until submitted and never leave the browser. This site stores only the result for each attempted riddle in local storage, so a visitor can resume their current round.

## Plain-language edition

The December 2026 editorial pass reviews each existing joke and Bible riddle individually. The review ledger records which fields changed, and never changes IDs, game scoring, official answers, references, or private device data. Keep a riddle's solution out of its question; use short, direct sentences without removing what makes the clue distinctive. Humour should come from a visible situation or surprising response, not from recognising an expression or knowing a particular culture. The four new joke topics are Curious Johnny, Pastors & priests, Lawyers & court, and Heaven & hell (imaginary or staged scenes). All additions are original, family-friendly text.

Any future shared-voting deployment must build its seed and category allowlist from the current site catalogue and keep published IDs stable. The static site's personal emoji reactions are separate from voting.

## New reading collections

- Short stories are original fiction unless expressly marked as a Bible-inspired retelling. Each entry includes a short summary, a complete narrative, a takeaway and a Scripture reference for discussion.
- Mind-blowing facts distinguish documented observations from Christian reflections. Every fact links to its supporting source. Sources are for reading and verification, not permission to copy their text.
- The two new JSON files are website-only. They do not change the Android feed, account access or guest APK.
