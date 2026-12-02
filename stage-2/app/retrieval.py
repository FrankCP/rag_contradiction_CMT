import math
import re
from collections import Counter

import numpy as np

from . import config, kb, llm

TOKEN = re.compile(r"\w+", re.U)


def tokens(s):
    return [t.lower() for t in TOKEN.findall(s)]


class BM25:
    def __init__(self, texts, k1=1.5, b=0.75):
        self.tf = [Counter(tokens(t)) for t in texts]
        self.length = [sum(tf.values()) for tf in self.tf]
        self.avg = sum(self.length) / max(len(texts), 1)
        df = Counter(w for tf in self.tf for w in tf)
        self.idf = {w: math.log(1 + (len(texts) - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.k1, self.b = k1, b

    def scores(self, query):
        q = tokens(query)
        out = np.zeros(len(self.tf))
        for i, (tf, n) in enumerate(zip(self.tf, self.length)):
            norm = self.k1 * (1 - self.b + self.b * n / self.avg)
            out[i] = sum(self.idf[w] * tf[w] * (self.k1 + 1) / (tf[w] + norm) for w in q if w in tf)
        return out


def rrf(*rankings, k=config.RRF_K):
    fused = np.zeros(len(rankings[0]))
    for scores in rankings:
        for rank, i in enumerate(np.argsort(-scores)):
            fused[i] += 1 / (k + rank + 1)
    return fused


class Reranker:
    def __init__(self, name):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(name, max_length=512, device=config.TORCH_DEVICE)

    def scores(self, query, texts):
        return self.model.predict([(query, t) for t in texts])


class HybridIndex:
    def __init__(self, chunks, graph=None):
        self.chunks = chunks
        self.bm25 = BM25([c["text"] for c in chunks])
        self.matrix = self._dense()
        self.reranker = Reranker(config.RERANKER) if config.RERANKER.lower() != "none" else None
        self.graph = graph

    def _dense(self):
        fp = kb.fingerprint()
        if config.INDEX_FILE.exists():
            with np.load(config.INDEX_FILE) as cached:
                if str(cached["fingerprint"]) == fp and cached["matrix"].shape[0] == len(self.chunks):
                    return cached["matrix"]
        m = np.asarray(llm.embed([c["text"] for c in self.chunks]), dtype=np.float32)
        m /= np.linalg.norm(m, axis=1, keepdims=True)
        np.savez(config.INDEX_FILE, matrix=m, fingerprint=np.array(fp))
        return m

    def search(self, query, k=config.TOP_K, mode=None):
        q = np.asarray(llm.embed([query])[0], dtype=np.float32)
        q /= np.linalg.norm(q)
        fused = rrf(self.matrix @ q, self.bm25.scores(query))
        cand = [int(i) for i in np.argsort(-fused)[:config.CANDIDATES]]
        if self.reranker:
            order = np.argsort(-self.reranker.scores(query, [self.chunks[i]["text"] for i in cand]))
            cand = [cand[j] for j in order]
        top = cand[:k]
        if (mode or config.RETRIEVE) == "ppr" and self.graph:
            top = self.graph.expand(query, cand, k)
        return [{**self.chunks[i], "score": round(float(fused[i]), 4), "via": "hybrid" if i in cand[:k] else "graph"}
                for i in top]
