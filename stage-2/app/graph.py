import json
import os
import re
import time
from collections import defaultdict
from difflib import SequenceMatcher
from itertools import combinations

import networkx as nx
import numpy as np
import requests

from . import config, llm
from .normalize import key, value

WIKIDATA = "https://www.wikidata.org/w/api.php"
TIME_KEYS = {"period", "time", "date", "year", "when", "time_scope"}
HEADERS = {"User-Agent": f"stage2-contradiction-research/0.1 ({os.environ.get('WIKI_CONTACT', 'HSE University lab script')})"}


def clean(c):
    c["subject"] = c["subject"].replace('"', "").strip()
    q = {k: str(v) for k, v in (c.get("qualifiers") or {}).items()}
    for k in [k for k in q if k.lower() in TIME_KEYS]:
        c["time_scope"] = c["time_scope"] or q[k]
        del q[k]
    c["qualifiers"] = q
    if c["time_scope"]:
        attr = re.sub(r"\s*\b(during|in|as of|on|at|for|since)?\s*" + re.escape(c["time_scope"].lower()) + r"\b", "",
                      c["attribute"].lower()).strip()
        c["attribute"] = attr or c["attribute"]
    return c


def load_claims():
    with config.CLAIMS_FILE.open(encoding="utf-8") as f:
        return [clean(c) for c in map(json.loads, f) if not c.get("failed") and c["subject"] and c["attribute"]]


def same_scope(a, b):
    qa, qb = a["qualifiers"], b["qualifiers"]
    return all(value(qa[k]) == value(qb[k]) for k in qa.keys() & qb.keys())


def search(name, tries=4):
    for i in range(tries):
        try:
            r = requests.get(WIKIDATA, params={"action": "wbsearchentities", "search": name, "language": "en",
                                               "limit": 1, "format": "json"}, headers=HEADERS, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(int(r.headers.get("Retry-After", 5 * (i + 1))))
                continue
            hits = r.json().get("search", [])
            return {"id": hits[0]["id"], "label": hits[0].get("label", name)} if hits else None
        except (requests.RequestException, ValueError):
            time.sleep(5 * (i + 1))
    return "error"


def link(subjects):
    cache = json.loads(config.LINKS_FILE.read_text(encoding="utf-8")) if config.LINKS_FILE.exists() else {}
    errors = 0
    for s in sorted(set(subjects) - set(cache)):
        hit = search(s)
        if hit == "error":
            errors += 1
            continue
        cache[s] = hit
        time.sleep(0.5)
    config.LINKS_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    if errors:
        print(f"{errors} subjects could not be looked up (network), run again later to retry them")
    return cache


def merge_attributes(claims):
    by_subject = defaultdict(set)
    for c in claims:
        by_subject[c["subject_key"]].add(c["attr_raw"])
    names = sorted({a for attrs in by_subject.values() for a in attrs})
    vec = np.asarray(llm.embed(names), dtype=np.float32)
    vec /= np.linalg.norm(vec, axis=1, keepdims=True)
    pos = {a: i for i, a in enumerate(names)}
    canon = {}
    for subj, attrs in by_subject.items():
        heads = []
        for a in sorted(attrs, key=len):
            h = next((h for h in heads if float(vec[pos[a]] @ vec[pos[h]]) >= config.ATTR_MERGE), None)
            if h is None:
                heads.append(a)
            canon[(subj, a)] = h or a
    for c in claims:
        c["attr_label"] = canon[(c["subject_key"], c["attr_raw"])]
        c["attr_key"] = key(c["attr_label"])


def build(claims, links):
    for c in claims:
        l = links.get(c["subject"])
        c["subject_key"] = l["id"] if l else key(c["subject"])
        c["subject_label"] = l["label"] if l else c["subject"]
        c["attr_raw"] = c["attribute"].strip().lower()
        c["value_key"] = value(c["value"])
    merge_attributes(claims)
    g = nx.MultiDiGraph()
    for c in claims:
        g.add_node(c["subject_key"], kind="entity", label=c["subject_label"])
        v = f"value:{c['value_key']}"
        g.add_node(v, kind="value", label=c["value"])
        g.add_edge(c["subject_key"], v, key=c["id"], attribute=c["attr_key"], time_scope=c["time_scope"],
                   source=c["source_ref"]["doc"], date=c["source_ref"]["date"], evidence=c["evidence"])
    return g


def same_value(a, b):
    if a["value_key"] == b["value_key"]:
        return True
    x, y = (re.sub(r"[^a-z0-9]", "", str(c["value"]).lower()) for c in (a, b))
    return not re.search(r"\d", x + y) and SequenceMatcher(None, x, y).ratio() >= 0.9


def conflicts(claims, docs=None):
    groups = defaultdict(list)
    for c in claims:
        if docs is None or c["source_ref"]["doc"] in docs:
            groups[(c["subject_key"], c["attr_key"])].append(c)
    out = []
    for (subj, attr), cs in groups.items():
        per_doc = defaultdict(set)
        for c in cs:
            per_doc[c["source_ref"]["doc"]].add((c["value_key"], json.dumps(c["qualifiers"], sort_keys=True)))
        if any(len(v) > 1 for v in per_doc.values()):
            continue
        for a, b in combinations(cs, 2):
            if a["source_ref"]["doc"] == b["source_ref"]["doc"] or same_value(a, b) or not same_scope(a, b):
                continue
            times = a["time_scope"].strip(), b["time_scope"].strip()
            ta, tb = set(a["value_key"].split()), set(b["value_key"].split())
            hint = ("partial_overlap" if ta < tb or tb < ta else
                    "update_suspected" if all(times) and times[0] != times[1] else "conflict")
            out.append({"subject": a["subject_label"], "subject_key": subj, "attribute": a["attr_label"], "hint": hint,
                        "a": a, "b": b})
    return out


def main():
    claims = load_claims()
    links = link([c["subject"] for c in claims])
    g = build(claims, links)
    with config.LINKED_FILE.open("w", encoding="utf-8") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in claims)
    nx.write_graphml(g, config.DATA / "claim_graph.graphml")
    found = conflicts(claims)
    with (config.DATA / "graph_conflicts.jsonl").open("w", encoding="utf-8") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in found)
    linked = sum(1 for v in links.values() if v)
    print(f"claims: {len(claims)}, subjects linked to Wikidata: {linked}/{len(links)}, "
          f"graph: {g.number_of_nodes()} nodes, {g.number_of_edges()} edges, conflict candidates: {len(found)}")
    for c in found[:10]:
        print(f"\n[{c['hint']}] {c['subject']} / {c['attribute']}\n  A: {c['a']['value']}  ({c['a']['source_ref']['title']})"
              f"\n  B: {c['b']['value']}  ({c['b']['source_ref']['title']})")


if __name__ == "__main__":
    main()