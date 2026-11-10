# Taxonomy v0.1: relations between two claims

Version 0.1, 2026-11-10. Unit of labelling: a pair of claims (A, B) from two sources or two versions of one document.

## Classes

| Class | Definition | Example |
|---|---|---|
| **contradiction** | A and B are about the same subject and attribute, their time frames overlap, and the values cannot both be true. | "Marie Curie was born on 7 November 1867." / "Marie Curie was born on 7 November 1869." |
| **temporal update** | Same subject and attribute, different values, and **external evidence** shows that the value changed over time (B replaces A). | "As of 2020, the city had 1.2 million people." / "As of 2025, the city had 1.4 million people." |
| **paraphrase** | Same subject, attribute and value, written differently (wording, number format, date format, word order). | "Moscow is one of twelve Hero Cities." / "Moscow is one of 12 Hero Cities." |
| **partial overlap** | Same subject; one claim adds or removes information without contradicting the other. | "The river flows through three countries." / "The river flows through three countries and is 1,200 km long." |
| **unrelated** | Different subjects, or the same subject with different attributes and no shared fact. | "The museum opens at 9 a.m." / "Penguins live in the Southern Hemisphere." |

## Decision procedure

Apply the questions in order and stop at the first answer.

1. Do A and B refer to the same subject (same entity, same Wikidata item if known)? **No → unrelated.**
2. Do they state a value for the same attribute? **No → partial overlap** if they share any fact, otherwise **unrelated**.
3. After normalisation (number words to digits, one date format, no thousands separators, units converted), are the values equal? **Yes → paraphrase** if nothing else changed, **partial overlap** if one claim adds information.
4. Is there external evidence that the value changed over time (see below)? **Yes → temporal update.**
5. Otherwise → **contradiction.**

## Evidence for "temporal update"

At least one of:
- different explicit dates or periods in the claims themselves ("as of 2020" / "as of 2025");
- a Wikidata statement with qualifiers `point in time` (P585), `start time` (P580) or `end time` (P582) that supports both values at different times;
- for version pairs: the later revision replaces the value and the edit comment or a cited source refers to new data ("2024 census", "updated figures").

Without such evidence, a change of value is labelled **contradiction**, even if an update seems likely. Annotators do not use their own world knowledge to decide.

## Special cases

- **Copy-edits in version pairs** ("twelve" → "12", "2019-11-21" → "21 November 2019") are **paraphrase**.
- **Vandalism or an obvious error that is later reverted** is **contradiction** between the two versions; the revert is recorded in the metadata.
- **Approximate values** ("about 13 million" / "13.1 million") are **paraphrase** if the precise value falls within the stated approximation, otherwise **contradiction**.
- **Different granularity** ("born in 1867" / "born on 7 November 1867") is **partial overlap**.
- **Opinions and estimates** ("considered the largest" / "one of the largest") are **partial overlap**, not contradiction. Disputed opinions are out of scope in v0.1.

## Mapping to CONFLICTS (Cattan et al., 2025)

CONFLICTS labels a question with ~10 sources; this taxonomy labels one pair of claims.

| CONFLICTS class | This taxonomy |
|---|---|
| No conflict | paraphrase, partial overlap or unrelated |
| Complementary information | partial overlap |
| Conflicting opinions or research outcomes | out of scope in v0.1 (closest: partial overlap) |
| Conflict due to outdated information (freshness) | temporal update |
| Conflict due to misinformation | contradiction |

## Expected model signals (to check in W6)

| Class | NLI P(contradiction) | MiniCheck P(supported) | bge-m3 cosine |
|---|---|---|---|
| contradiction | high | low | high |
| temporal update | high | low | high |
| paraphrase | low | high | high |
| partial overlap | low | low or medium | high |
| unrelated | low | low | low |

Contradiction and temporal update look the same to all three models. Only the external time evidence separates them (H3).

## Open questions for v0.2
- Should "conflicting opinions" become a separate class?
- How to treat a change that is a correction of an old error (the old value was never true)?
- Minimum evidence for "update" when the claims themselves carry no dates.
