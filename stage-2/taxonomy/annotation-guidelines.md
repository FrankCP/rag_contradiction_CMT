# Labelling guidelines v0.1

For the pilot labelling of version pairs (T0). Read together with `taxonomy-v0.1.md`.

## What you label

One record = a pair of sentences (A = old version, B = new version, or A and B from two sources), with the article title, the date and the edit comment.

Skip the record (label `skip`) if A or B is not a factual sentence:
- wiki markup or table rows (`|5||Merdeka 118||Kuala Lumpur||...`);
- infobox fields (`| nationalcaps3 = 202`), unless the field is the only place where the fact appears;
- image file names, captions without a fact, category names, section headings.

## Fields

| Field | Values |
|---|---|
| `class` | contradiction, temporal update, paraphrase, partial overlap, unrelated, skip |
| `update_suspected` | yes / no (only with contradiction) |
| `correction` | yes / no (only with contradiction) |
| `opinion` | yes / no (only with partial overlap) |
| `evidence` | the text that proves a temporal update: a date in the claims, a Wikidata qualifier or the edit comment; empty otherwise |
| `note` | free text, only if the case was hard |

## Procedure

1. Read A and B. Then read the edit comment.
2. Answer the five questions of the taxonomy in order: same subject → same attribute → equal values after normalisation → evidence of change over time → otherwise contradiction.
3. Label by the most serious change if the pair has several (contradiction or temporal update, then partial overlap, then paraphrase).
4. Do not search the web and do not use your own knowledge of the facts. Use only A, B, the date and the edit comment. Wikidata may be checked only for `evidence`.
5. Spend at most 2 minutes per pair. If unsure, choose the best class and write a `note`.

## Examples from real Wikipedia edits (July–September 2026)

### contradiction
| A | B | Comment | Label |
|---|---|---|---|
| Lakhta Center: 86 floors | Lakhta Center: 87 floors | "Corrected Lakhta Center floor count from 86 to 87" | contradiction, correction = yes |
| "...most goals in the FIFA World Cup (19)..." | "...most goals in the FIFA World Cup (20)..." | "Messi 7/20" | contradiction, update_suspected = yes (the comment does not say what changed or when) |

### temporal update
| A | B | Comment | Label |
|---|---|---|---|
| "...most goals in the FIFA World Cup (20)..." | "...most goals in the FIFA World Cup (21)..." | "lead: update world cup goals count" | temporal update, evidence = edit comment |
| "Council on Tall Buildings and Urban Habitat" | "Council on Vertical Urbanism (previously "Council on Tall Buildings and Urban Habitat")" | "CTBUH is now CVU" | temporal update, evidence = "previously", edit comment |

### paraphrase
| A | B | Comment | Label |
|---|---|---|---|
| "Moscow is one of twelve Hero Cities." | "Moscow is one of 12 Hero Cities." | "CE - consistency of numbers" | paraphrase |
| "...the first 2 lines were completed and launched on 2019-11-21." | "...the first two were completed and launched on 21 November 2019." | "CE - consistency of dates" | paraphrase |

### partial overlap
| A | B | Comment | Label |
|---|---|---|---|
| "He led Argentina to another victory at the 2022 Finalissima, where he was named player of the match." | "He led Argentina to another victory over Italy at the 2022 Finalissima, where he was named player of the match, providing two assists in the 3–0 win." | (section edit) | partial overlap |
| "Tallest building in the Western Hemisphere." | "Tallest building in the Western Hemisphere, the United States and New York City." | "Updated U.S. information" | partial overlap |

### unrelated
Rare in version pairs; common in pairs from two retrieved sources.
| A | B | Label |
|---|---|---|
| "The museum opens at 9 a.m. on weekdays." | "Penguins live mostly in the Southern Hemisphere." | unrelated |
| "Messi enrolled in the Royal Spanish Football Federation in February 2002." | "The Moscow Metro comprises 12 lines with 203 stations." | unrelated |

## Hard cases

| Case | Example | Label |
|---|---|---|
| Less precise date | "On 13 December 2025, ... a statue was unveiled" / "In December 2025, ... a statue was unveiled" | partial overlap (different granularity) |
| Less precise date | "joined Inter Miami in July 2023" / "joined Inter Miami in 2023" | partial overlap |
| Information removed | "...confirmed their romance in an interview in January 2009, before going public a month later during a carnival in Sitges..." / "...confirmed their romance in an interview in January 2009." | partial overlap |
| Information removed and added | "...an offer to join Arsenal, his first from a foreign club." / "...an offer to join Arsenal, but he chose to remain in Barcelona." | partial overlap |
| Entity renamed | "Merdeka 118" / "Merdeka Maybank Tower" (comment "Renamed Merdeka 118") | temporal update, evidence = edit comment; skip if the pair is a table row |
| Official name changed in the text | "the Soviet State Committee of Defence" / "the State Defense Committee" | paraphrase (same body, different translation) |
| Spelling variant | "centre" / "center", "Savior" / "Saviour" | paraphrase |
| Tense change | "has been eligible to play for both national teams" / "was eligible to play for both national teams" | paraphrase; write a `note` |
| Typo added and reverted | "This is a list..." / "DThis is a list..." | skip |

## Disagreements

Both annotators label independently. Disagreements are discussed after Cohen's kappa is computed; the guidelines are updated, and the change is recorded with the date in this file.

## Change log
- 2026-11-10: v0.1.
