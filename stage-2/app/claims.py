import argparse
import json
import time

from . import config, kb, llm

SCHEMA = {
    "type": "object",
    "properties": {"claims": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "subject": {"type": "string"}, "attribute": {"type": "string"}, "value": {"type": "string"},
            "qualifiers": {"type": "object", "additionalProperties": {"type": "string"}},
            "time_scope": {"type": "string"}, "confidence": {"type": "number"}, "evidence": {"type": "string"}},
        "required": ["subject", "attribute", "value", "qualifiers", "time_scope", "confidence", "evidence"]}}},
    "required": ["claims"]}

PROMPT = """Extract the atomic factual claims from the passage.
Rules:
- subject: the common full name of the entity the claim is about, without quotes (resolve pronouns, e.g. "Lionel Messi", not "he").
- attribute: a short, general property name in lower case (e.g. "world cup goals", "number of lines", "population"). Never put dates, periods or places in the attribute.
- value: the value exactly as stated, including the unit.
- qualifiers: other conditions as key-value strings (e.g. {{"competition": "FIFA World Cup"}}), or {{}}.
- time_scope: the date or period the claim holds for (e.g. "2026", "World War II"), if the passage states one, otherwise "". Periods go here, not in qualifiers.
- confidence: 0-1, how clearly the passage states the claim.
- evidence: the exact sentence from the passage that contains the claim.
Only claims stated in the passage. Skip opinions. Return JSON only.

Passage (from "{title}"):
{text}"""


def valid(data):
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        return "the top level must be an object with a 'claims' list"
    for c in data["claims"]:
        missing = [k for k in SCHEMA["properties"]["claims"]["items"]["required"] if k not in c]
        if missing:
            return f"a claim is missing {missing}"
    return None


def extract(chunk, repairs=2):
    messages = [{"role": "user", "content": PROMPT.format(title=chunk["title"], text=chunk["text"])}]
    for attempt in range(repairs + 1):
        raw = llm.chat(messages, max_tokens=1500, fmt=SCHEMA, temperature=0)
        try:
            data = json.loads(raw)
            error = valid(data)
        except json.JSONDecodeError as e:
            error = f"invalid JSON: {e}"
        if not error:
            return data["claims"], attempt
        messages += [{"role": "assistant", "content": raw},
                     {"role": "user", "content": f"Fix this: {error}. Return the corrected JSON only."}]
    return None, repairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    chunks, counter = kb.chunks(kb.load()), {}
    for c in chunks:
        counter[c["doc"]] = counter.get(c["doc"], -1) + 1
        c["chunk_id"] = f"{c['doc']}#{counter[c['doc']]}"
    done = set()
    if config.CLAIMS_FILE.exists():
        done = {json.loads(line)["source_ref"]["chunk"] for line in config.CLAIMS_FILE.open(encoding="utf-8")}
    todo = [c for c in chunks if c["chunk_id"] not in done][:args.limit or None]
    print(f"{len(chunks)} chunks, {len(done)} done, {len(todo)} to process")

    stats = {"claims": 0, "repaired": 0, "failed": 0}
    t0 = time.time()
    with config.CLAIMS_FILE.open("a", encoding="utf-8") as f:
        for i, c in enumerate(todo, 1):
            claims, repairs = extract(c)
            if claims is None:
                stats["failed"] += 1
                claims = [{"subject": "", "attribute": "", "value": "", "qualifiers": {}, "time_scope": "",
                           "confidence": 0, "evidence": "", "failed": True}]
            stats["repaired"] += repairs > 0
            ref = {"doc": c["doc"], "chunk": c["chunk_id"], "title": c["title"], "url": c["url"], "date": c["date"]}
            for j, cl in enumerate(claims):
                f.write(json.dumps({"id": f"{c['chunk_id']}/{j}", **cl, "source_ref": ref}, ensure_ascii=False) + "\n")
            stats["claims"] += sum(not cl.get("failed") for cl in claims)
            f.flush()
            print(f"[{i}/{len(todo)}] {c['chunk_id']}: {len(claims)} claims ({time.time() - t0:.0f} s)")
    print(stats)


if __name__ == "__main__":
    main()