import argparse
import json
import os
import time
from collections import defaultdict
from pathlib import Path

import requests

SPARQL = "https://query.wikidata.org/sparql"
CONTACT = os.environ.get("WIKI_CONTACT", "HSE University lab script")
HEADERS = {"User-Agent": f"stage2-contradiction-research/0.1 ({CONTACT})", "Accept": "application/sparql-results+json"}
HERE = Path(__file__).resolve().parent
CLASSES = {"Q6256": "country", "Q1637706": "city with millions of inhabitants"}

QUERY = {
    "P6": """SELECT ?item ?itemLabel ?value ?valueLabel ?start ?end WHERE {
  ?item wdt:P31 wd:%s ; p:P6 ?st . ?st ps:P6 ?value ; wikibase:rank ?rank .
  FILTER(?rank != wikibase:DeprecatedRank)
  OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }""",
    "P1082": """SELECT ?item ?itemLabel ?value ?time WHERE {
  ?item wdt:P31 wd:%s ; p:P1082 ?st . ?st ps:P1082 ?value ; pq:P585 ?time ; wikibase:rank ?rank .
  FILTER(?rank != wikibase:DeprecatedRank)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }""",
}


def run(query, tries=5):
    for i in range(tries):
        r = requests.get(SPARQL, params={"query": query}, headers=HEADERS, timeout=120)
        if r.status_code in (429, 500, 502, 503, 504):
            wait = int(r.headers.get("Retry-After", 10 * (i + 1)))
            print(f"  status {r.status_code}, waiting {wait} s")
            time.sleep(wait)
            continue
        r.raise_for_status()
        time.sleep(2)
        return [{k: v["value"] for k, v in b.items()} for b in r.json()["results"]["bindings"]]
    r.raise_for_status()


def qid(uri):
    return uri.rsplit("/", 1)[-1]


def head_changes(rows, start, kind):
    by_item = defaultdict(dict)
    for r in rows:
        if "start" in r:
            by_item[(qid(r["item"]), r["itemLabel"])][(r["start"][:10], qid(r["value"]))] = r
    out = []
    for (item, label), st in by_item.items():
        seq = [st[k] for k in sorted(st)]
        for prev, cur in zip(seq, seq[1:]):
            if cur["start"][:10] >= start and prev["value"] != cur["value"]:
                out.append({
                    "subject": label, "subject_id": item, "subject_type": kind, "property": "P6",
                    "attribute": "head of government",
                    "old": f"The head of government of {label} is {prev['valueLabel']}.",
                    "new": f"The head of government of {label} is {cur['valueLabel']}.",
                    "old_value": prev["valueLabel"], "new_value": cur["valueLabel"],
                    "evidence": {"old_start": prev.get("start", "")[:10], "old_end": prev.get("end", "")[:10],
                                 "new_start": cur["start"][:10]}})
    return out


def population_changes(rows, since, kind):
    by_item = defaultdict(dict)
    for r in rows:
        by_item[(qid(r["item"]), r["itemLabel"])][r["time"][:10]] = round(float(r["value"]))
    out = []
    for (item, label), series in by_item.items():
        dates = sorted(series)
        if len(dates) < 2 or dates[-1][:4] < since:
            continue
        d0, d1 = dates[-2], dates[-1]
        if series[d0] == series[d1]:
            continue
        out.append({
            "subject": label, "subject_id": item, "subject_type": kind, "property": "P1082",
            "attribute": "population",
            "old": f"The population of {label} is {series[d0]:,}.",
            "new": f"The population of {label} is {series[d1]:,}.",
            "old_value": series[d0], "new_value": series[d1],
            "evidence": {"old_point_in_time": d0, "new_point_in_time": d1}})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2026-07-01")
    ap.add_argument("--pop-since", default="2024")
    ap.add_argument("--out", default=str(HERE / "wikidata_updates.jsonl"))
    args = ap.parse_args()

    records = []
    for cls, kind in CLASSES.items():
        heads = run(QUERY["P6"] % cls)
        pops = run(QUERY["P1082"] % cls)
        h, p = head_changes(heads, args.start, kind), population_changes(pops, args.pop_since, kind)
        print(f"{kind}: {len(heads)} P6 rows -> {len(h)} changes since {args.start}; "
              f"{len(pops)} P1082 rows -> {len(p)} changes with a value from {args.pop_since} or later")
        records += h + p

    with open(args.out, "w", encoding="utf-8") as f:
        for i, r in enumerate(records, 1):
            f.write(json.dumps({"id": f"wd-{i}", **r, "label_hint": "update", "license": "CC0"},
                               ensure_ascii=False) + "\n")
    print(f"\nsaved {len(records)} records to {args.out}")
    for r in records[:5]:
        print(f"  {r['old']}  ->  {r['new']}  {r['evidence']}")


if __name__ == "__main__":
    main()
