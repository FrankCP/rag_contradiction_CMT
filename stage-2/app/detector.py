import itertools
import json
import re
from collections import defaultdict

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from . import config, graph, kb, llm

STOP = set("the a an of and or in on at to for with by from is was are were be been as that this it its his her their "
           "has have had which who also".split())
NEG = {"not", "no", "never", "neither", "nor", "cannot"}


def content_words(s):
    return {w for w in re.findall(r"\w+", s.lower()) if w not in STOP and w not in NEG and len(w) > 1}


def jaccard(a, b):
    a, b = content_words(a), content_words(b)
    return len(a & b) / len(a | b) if a | b else 0.0


class NLI:
    def __init__(self, name, batch=32):
        self.device = config.TORCH_DEVICE
        self.tok = AutoTokenizer.from_pretrained(name)
        self.model = AutoModelForSequenceClassification.from_pretrained(name).to(self.device).eval()
        self.c = [i for i, l in self.model.config.id2label.items() if l.lower().startswith("contra")][0]
        self.batch = batch

    @torch.no_grad()
    def contradiction(self, pairs):
        out = []
        for i in range(0, len(pairs), self.batch):
            a, b = zip(*pairs[i:i + self.batch])
            enc = self.tok(list(a) + list(b), list(b) + list(a), return_tensors="pt", padding=True,
                           truncation=True, max_length=256).to(self.device)
            p = torch.softmax(self.model(**enc).logits, -1)[:, self.c].cpu().numpy()
            n = len(a)
            out += np.maximum(p[:n], p[n:]).tolist()
        return out


class Detector:
    def __init__(self):
        self.nli = NLI(config.NLI_MODEL)
        self.claims = []
        self.mode = config.MATCH
        if self.mode == "graph" and not config.LINKED_FILE.exists():
            print(f"[detector] {config.LINKED_FILE.name} not found, using gates")
            self.mode = "gates"
        if self.mode == "graph":
            with config.LINKED_FILE.open(encoding="utf-8") as f:
                self.claims = [json.loads(line) for line in f]

    def find(self, results):
        return self.find_graph(results) if self.mode == "graph" else self.find_gates(results)

    def find_graph(self, results):
        texts = defaultdict(list)
        for i, r in enumerate(results):
            texts[r["doc"]].append(i)
        claims = []
        for c in self.claims:
            hits = [i for i in texts.get(c["source_ref"]["doc"], []) if c["evidence"] and c["evidence"] in results[i]["text"]]
            if hits:
                claims.append({**c, "result": hits[0]})
        found = graph.conflicts(claims)
        if not found:
            return []
        probs = self.nli.contradiction([(c["a"]["evidence"], c["b"]["evidence"]) for c in found])
        side = lambda c: {"text": c["evidence"], "title": results[c["result"]]["title"],
                          "url": results[c["result"]]["url"], "date": results[c["result"]]["date"], "value": c["value"]}
        out = [{"a": side(c["a"]), "b": side(c["b"]), "subject": c["subject"], "attribute": c["attribute"],
                "hint": c["hint"], "p_contradiction": round(p, 3), "match": "graph"} for c, p in zip(found, probs)]
        return sorted(out, key=lambda c: -c["p_contradiction"])

    def find_gates(self, results):
        sents = [(i, s) for i, r in enumerate(results) for s in kb.sentences(r["text"])]
        pairs = [(x, y) for x, y in itertools.combinations(sents, 2) if results[x[0]]["doc"] != results[y[0]]["doc"]]
        if not pairs:
            return []
        uniq = sorted({s for _, s in sents})
        vec = np.asarray(llm.embed(uniq), dtype=np.float32)
        vec /= np.linalg.norm(vec, axis=1, keepdims=True)
        pos = {s: j for j, s in enumerate(uniq)}
        kept = [(x, y, jaccard(x[1], y[1]), float(vec[pos[x[1]]] @ vec[pos[y[1]]])) for x, y in pairs]
        kept = [k for k in kept if k[2] >= config.WORD_GATE or k[3] >= config.COS_GATE]
        if not kept:
            return []
        probs = self.nli.contradiction([(x[1], y[1]) for x, y, _, _ in kept])
        conflicts = [{"a": {"text": x[1], "title": results[x[0]]["title"], "url": results[x[0]]["url"],
                            "date": results[x[0]]["date"]},
                      "b": {"text": y[1], "title": results[y[0]]["title"], "url": results[y[0]]["url"],
                            "date": results[y[0]]["date"]},
                      "p_contradiction": round(p, 3), "word_overlap": round(o, 3), "cosine": round(c, 3)}
                     for (x, y, o, c), p in zip(kept, probs) if p >= config.NLI_THRESHOLD]
        return sorted(conflicts, key=lambda c: -c["p_contradiction"])
