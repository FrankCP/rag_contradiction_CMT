\## API test (10.11.2026)

\- 3 articles, July–November 2026: 130 sentence pairs, 46 with a changed number or date.

\- Most of the 46 are copy-edits (twelve -> 12, date format), not factual changes.

\- T1 needs: number and date normalisation, and filtering by edit comment (CE, copyedit, typo, wording).

\- Copy-edits are useful as hard "paraphrase" examples.



\## Collection results (Week 2, 2026-11-18)



\### Wikipedia edit pairs (main dataset)

\- Script: data/version-pairs/collect\_pairs.py; articles in titles.txt (30 articles).

\- Period 2026-07-01 to 2026-11-15, up to 20 edits per article per month.

\- Removed: reverted edits, reverts, bot edits, copy-edits (number words, date formats, date precision), table and infobox lines.

\- Result: data/version-pairs/candidates.jsonl, 512 candidate pairs: value\_change 90, entity\_change 257, detail\_added 98, detail\_removed 67.



\### Wikidata changes (source of the update class)

\- Script: data/wikidata/collect\_wikidata.py (countries and cities with millions of inhabitants).

\- P6 head of government: 7 changes with a start date after 2026-07-01.

\- P1082 population: 82 changes where the newest value is dated 2024 or later; most of them are older than the July-November window.

\- Result: data/wikidata/wikidata\_updates.jsonl, 89 records with dates (P580/P582/P585). Values are Wikidata's claims; a few were checked by hand against Wikipedia.



\## Licence obligations

\- Wikipedia text is CC BY-SA 4.0. Every candidate pair keeps the article title, revision ids and the diff URL, which is the attribution.

\- Any dataset released from these pairs is shared under CC BY-SA 4.0 with the same attribution, and changes (sentence splitting, cleaning) are stated.

\- Wikidata statements are CC0; the item id and dates are kept for traceability, no attribution required.

