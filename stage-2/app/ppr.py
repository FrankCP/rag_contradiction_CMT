import json
import re
from collections import defaultdict

import networkx as nx

from . import config

ALPHA = 0.85
SLOTS = 2


def chunk_ids(chunks):
    seen = defaultdict(int)
    out = []
    for c in chunks:
        out.append(f"{c['doc']}#{seen[c['doc']]}")
        seen[c["doc"]] += 1
    return out


class GraphSearch:
    def __init__(self, chunks, claims_file=None):
        self.ids = chunk_ids(chunks)
        self.pos = {cid: i for i, cid in enumerate(self.ids)}
        self.g = nx.Graph()
        self.names = {}
        path = claims_file or config.LINKED_FILE
        with open(path, encoding="utf-8") as f:
            claims = [json.loads(line) for line in f]
        for c in claims:
            cid = c["source_ref"]["chunk"]
            if cid not in self.pos:
                continue
            ent, sa = f"e:{c['subject_key']}", f"a:{c['subject_key']}|{c['attr_key']}"
            self.g.add_edge(f"c:{cid}", ent)
            self.g.add_edge(f"c:{cid}", sa)
            self.g.add_edge(ent, sa)
            label = c.get("subject_label", c["subject"]).lower()
            if len(label) > 3:
                self.names[label] = ent

    def entities(self, query):
        q = query.lower()
        return [e for name, e in self.names.items() if re.search(r"\b" + re.escape(name) + r"\b", q)
                or all(w in q for w in name.split() if len(w) > 3) and len(name.split()) > 1]

    def rank(self, query, seeds):
        p = {f"c:{self.ids[i]}": 1 / (r + 1) for r, i in enumerate(seeds) if f"c:{self.ids[i]}" in self.g}
        for e in self.entities(query):
            p[e] = p.get(e, 0) + 1.0
        if not p:
            return []
        pr = nx.pagerank(self.g, alpha=ALPHA, personalization=p)
        nodes = sorted((n for n in pr if n.startswith("c:")), key=lambda n: -pr[n])
        return [self.pos[n[2:]] for n in nodes]

    def attrs(self, i):
        node = f"c:{self.ids[i]}"
        return {n for n in self.g[node] if n.startswith("a:")} if node in self.g else set()

    def expand(self, query, cand, k, slots=SLOTS):
        keep = cand[:k]
        anchor = set().union(*(self.attrs(i) for i in keep[:k - slots])) if k > slots else set()
        extra = [i for i in self.rank(query, cand) if i not in keep and self.attrs(i) & anchor][:slots]
        return keep[:k - len(extra)] + extra
