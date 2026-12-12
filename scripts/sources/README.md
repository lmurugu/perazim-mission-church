# Historical hymnal index source

`sankey-1921-index.md` is the exact input from [Perazim PR #11, commit fe8a73b](https://github.com/lmurugu/perazim-mission-church/pull/11/commits/fe8a73b679bea0d00bef4b86f43b890467eac919). It identifies all 1,200 entries in the 1921 edition of *Sacred Songs and Solos*. The public page uses the number, first line, original subject grouping and page URL only. Some first lines in the source are abbreviated. No full lyrics, music or scan files are copied into the website or Android content feed.

Run `python3 scripts/sync_site.py` after editing the source. It checks that numbers 1–1,200 occur once, in order, grouped into 40 sections with matching Archive links.
