# Prototype v0 demo (stage-1 detector), 2026-11-10

## Setup

- Knowledge base: 44 documents built from real Wikipedia edits, July–September 2026 (`make_demo_kb.py`); each revision is a separate source.
- Search: BM25 + bge-m3 (RRF), reranker bge-reranker-v2-m3, top 5.
- Detector: stage-1 configuration, unchanged. Sentence pairs from different sources; gate word overlap ≥ 0.10 or cosine ≥ 0.50; NLI cross-encoder/nli-deberta-v3-base, max over both directions; threshold 0.05.
- Answer: qwen3.5:9b, no reasoning mode; the prompt asks to report both values when sources disagree.
- Hardware: PC, RTX 3070 Laptop (8 GB); NLI and reranker on CPU.

## Results

| Question | Conflicts flagged | Correct | Verdict |
|---|---|---|---|
| How many World Cup goals has Messi scored? | 10 | 0 contradictions (1 temporal update) | False alarms; the real conflict (19 / 20 / 21) was not retrieved |
| How many administrative okrugs does Moscow have? | 5 | 0 | False alarms between different attributes; the answer repeats one |
| How many lines does the Moscow Metro have? | 1 (P = 0.25) | 0 | False alarm between unrelated sentences; answer correct |
| When did Messi join Inter Miami? | 0 | — | Correct |

### 1. How many World Cup goals has Messi scored?

Answer: "The provided context contains conflicting information regarding Messi's World Cup goal count. Some sources state he surpassed Miroslav Klose with 18 career World Cup goals, while another source claims his tally reached 20 goals after scoring in a match against Cape Verde. Therefore, the exact number of World Cup goals scored by Messi cannot be determined from these passages due to the disagreement between them."

| A | B | P | Taxonomy label |
|---|---|---|---|
| rev. 1362049209: "On 22 June, following a brace against Austria in a 2–0 win, Messi surpassed Miroslav Klose and then Marta to become the all-time leading World Cup goalscorer of any gender, with 18 career World Cup goals." | rev. 1362527709: "Argentina built their team around Messi ahead of the 2010 FIFA World Cup and 2011 Copa América; Messi scored no goals during either tournament, as the team suffered quarter-final exits on both occasions." | 1.0 | unrelated (different events) |
| rev. 1362049209: "On 27 June, after scoring a free-kick in a 3–1 win against Jordan in Argentina's final group match, Messi became the first player to score in seven consecutive World Cup matches." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 1.0 | unrelated |
| rev. 1362089112: "The next year, Messi contributed one goal and one assist at the 2019 Copa América." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 1.0 | unrelated |
| rev. 1362089112: "In 2024, Argentina won the Copa América for a second consecutive time, with Messi setting a new record for most appearances at Copa América tournaments, with 39." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 1.0 | unrelated |
| rev. 1362089112: "On 22 June, after scoring two goals against Austria in a 2–0 win, Messi surpassed Miroslav Klose and Marta to become the all-time leading World Cup goalscorer of any gender, with 18 career World Cup goals." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 1.0 | unrelated |
| rev. 1362510121: "In the first knockout round of the tournament, Messi scored in his eighth consecutive match as Argentina defeated Cape Verde 3–2, bringing his career tallies of both World Cup match wins and World Cup goals to 20." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 1.0 | unrelated |
| rev. 1362089112: "On 27 June, Messi scored his 19th career World Cup goal during a 3–1 win against Jordan in the group stage, becoming the first player to score in seven consecutive World Cup matches." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 1.0 | unrelated |
| rev. 1362049209: "On 27 June, after scoring a free-kick in a 3–1 win against Jordan..." | rev. 1362089112: "On 22 June, after scoring two goals against Austria... with 18 career World Cup goals." | 0.989 | partial overlap (different matches) |
| rev. 1362049209: "On 22 June... with 18 career World Cup goals." | rev. 1362089112: "On 27 June, Messi scored his 19th career World Cup goal..." | 0.876 | temporal update (dates 22 June / 27 June) |
| rev. 1362089112: "After winning the 2005 Ballon d'Or, Messi's teammate Ronaldinho remarked, "I'm not even the best at Barça" in reference to the 18-year-old Messi." | rev. 1362527709: 2010 World Cup / 2011 Copa América, no goals | 0.778 | unrelated |

### 2. How many administrative okrugs does Moscow have?

Answer: "Based on the provided context, sources [1] and [2] state that Moscow is divided into 12 administrative okrugs. However, source [3] (and its duplicate in source [4]) claims that local administration is carried out through 11 prefectures, creating a conflict regarding the number of administrative divisions. Additionally, the "Conflicts found between sources" section lists discrepancies between the statement about 12 okrugs and the statement about 11 prefectures."

| A | B | P | Taxonomy label |
|---|---|---|---|
| rev. 1375161479: "...a "mega-city" of twenty million people, to develop "harmonically"." | rev. 1375162727: "Local administration is carried out through 11 prefectures, ... and 125 regional administrations." | 0.959 | unrelated |
| rev. 1375162727: "...a "mega-city" of 20 million people..." | rev. 1375161479: "Local administration is carried out through eleven prefectures, ..." | 0.919 | unrelated |
| rev. 1375162727: "The city of Moscow is divided into 12 administrative okrugs and 125 districts." | rev. 1375161479: "Local administration is carried out through eleven prefectures, ..." | 0.804 | partial overlap (different attributes) |
| rev. 1375161479: "Today, the Moscow Metro comprises twelve lines, mostly underground with a total of 203 stations." | rev. 1375162727: "Local administration is carried out through 11 prefectures, ..." | 0.654 | unrelated |
| rev. 1375162727: "Today, the Moscow Metro comprises 12 lines, ..." | rev. 1375161479: "Local administration is carried out through eleven prefectures, ..." | 0.358 | unrelated |

### 3. How many lines does the Moscow Metro have?

Answer: "Sources [1] and [2] both state that the Moscow Metro comprises 12 lines. Source [3] mentions "five projected lines" but does not provide a total count for the entire system, while sources [4] and [5] discuss metro terminals without specifying the total number of lines."

| A | B | P | Taxonomy label |
|---|---|---|---|
| rev. 1375158355: "The Kremlin once again became the seat of power, political centre of the new state." | rev. 1375159101: "It started operation in 1935 and immediately became the centerpiece of the transportation system." | 0.249 | unrelated |

### 4. When did Messi join Inter Miami?

Answer: "According to the provided texts, Lionel Messi joined the Major League Soccer club Inter Miami in July 2023 (source [1]) or in 2023 (source [2]). The sources agree on the year but differ slightly on the specific month mentioned."

No conflicts flagged.

## Findings

1. Paraphrases from copy-edits ("twelve" / "12") produced no false conflicts.
2. Matching is the main error: in a single-topic knowledge base almost every sentence pair passes the cosine ≥ 0.50 gate (the lowest value of the stage-1 grid), and the NLI model labels pairs about different events or attributes as contradictions (P up to 1.0).
3. A temporal update ("18 goals on 22 June" / "19th goal on 27 June") is flagged as a contradiction; the stage-1 detector has no notion of time.
4. A real conflict (the World Cup goals record: 19 / 20 / 21 across revisions) was not retrieved for the question.
5. False conflicts propagate into the answer (question 2).
6. The threshold 0.05 flags low-confidence pairs (P = 0.25, question 3).

## Implications for the plan

- W2: claim extraction with subject, attribute, value and time; matching by same subject + same attribute in the claim graph (findings 2, 3).
- W3: retrieval of all versions of a fact for the conflict query (finding 4); calibration on real pairs (findings 5, 6, H1).
- W6–W7: external time evidence to separate updates from contradictions (finding 3, H3).
- Thresholds are not tuned on these four questions; they are the first test of the stage-1 configuration on real data.


## Week 2 update (graph matching, 2026-11-18)

Same 4 questions, MATCH=graph: claims are extracted from the passages, linked to Wikidata, and two sources are compared only when they share the same subject and attribute. This replaces the word-overlap / cosine gates of Week 1.

| Question | Week 1 flagged | Week 2 flagged | Real conflicts |
|---|---|---|---|
| How many World Cup goals has Messi scored? | several | 0 conflicts, 1 "other difference" (Copa América 2019 vs 2010/2011, different tournaments) | 0 |
| How many administrative okrugs does Moscow have? | yes (12 vs twelve) | 0 | 0 |
| How many lines does the Moscow Metro have? | yes (12 vs twelve) | 0 | 0 |
| When did Messi join Inter Miami? | yes (July 2023 vs 2023) | 0 | 0 |

Findings:
- 16 flagged pairs in Week 1 -> 0 conflicts in Week 2 on the same questions; number words, spelling variants and date precision no longer trigger conflicts.
- The goal timeline (18 on 22 June -> 19 on 27 June -> 20 after the knockout round) is not flagged: claims with different dates are kept apart.
- Pairs whose claims have different dates are shown as "other differences" (update_suspected), and pairs where one value contains the other as partial_overlap; only real conflicts go into the answer prompt.
- Whole collection: 79 passages, 258 claims, 39/49 subjects linked to Wikidata, 8 candidates: 5 real changes of the World Cup goal record (19 -> 20 -> 21), 2 possible updates, 1 partial overlap.
- Graph errors fixed during the week: different attributes merged by embeddings ("number of theaters" vs "number of cinemas"), spelling variants (centre/center), attributes with several true values (cathedrals of Moscow), failed Wikidata lookups. Candidates went from 44 to 8.

Open:
- With 0 conflicts flagged, the LLM still reports "18 vs 20 goals" as a disagreement although the sources describe a timeline; the answer step needs the dates (W6-W7).
- Recall cannot be measured until the labelled pairs exist (W3).
- Claim extraction returns confidence 1.0 for almost every claim, so it is not usable for calibration.
- Tables (List of tallest buildings) give 0 claims; extraction works only on running text.
- Latency: search 15-19 s (reranker on CPU), detection 0-0.8 s, answer 4-16 s.