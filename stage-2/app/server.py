import time
from typing import Literal
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from . import config, kb, llm
from .detector import Detector
from .ppr import GraphSearch
from .retrieval import HybridIndex

VERSION = "0.1.0"

SYSTEM = ("You answer questions using ONLY the numbered context passages. Answer in 2-4 sentences. "
          "If the context lists conflicts between sources, do not pick one value silently: state that the sources "
          "disagree and give each value with its source number. If the context has no answer, say so.")

state = {}


class Query(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    k: int = Field(default=config.TOP_K, ge=1, le=10)
    retrieve: Literal["hybrid", "ppr"] | None = None


@asynccontextmanager
async def lifespan(_):
    if not llm.alive():
        raise RuntimeError("Ollama is not running")
    chunks = kb.chunks(kb.load())
    state["chunks"] = chunks
    graph = GraphSearch(chunks) if config.LINKED_FILE.exists() else None
    state["index"] = HybridIndex(chunks, graph)
    state["detector"] = Detector()
    print(f"[app] {len(chunks)} chunks indexed")
    yield


app = FastAPI(title="Contradiction-aware RAG", version=VERSION, lifespan=lifespan)


@app.get("/health")
def health():
    index = state.get("index")
    return {"status": "ok", "version": VERSION, "ollama": llm.alive(), "chunks": len(state.get("chunks", [])),
            "embed_model": config.EMBED_MODEL, "llm_model": config.LLM_MODEL, "nli_model": config.NLI_MODEL,
            "reranker": config.RERANKER, "match": state["detector"].mode if "detector" in state else None,
            "retrieve": config.RETRIEVE, "graph": bool(index and index.graph)}


@app.post("/search")
def search(q: Query):
    return {"query": q.query, "results": state["index"].search(q.query, q.k, q.retrieve)}


@app.post("/ask")
def ask(q: Query):
    t0 = time.time()
    results = state["index"].search(q.query, q.k, q.retrieve)
    t1 = time.time()
    conflicts = state["detector"].find(results)
    t2 = time.time()
    context = "\n\n".join(f"[{i}] ({r['title']}) {r['text']}" for i, r in enumerate(results, 1))
    real = [c for c in conflicts if c.get("hint", "conflict") == "conflict"]
    if real:
        lines = [f"- \"{c['a']['text']}\" vs \"{c['b']['text']}\"" for c in real[:5]]
        context += "\n\nConflicts found between sources:\n" + "\n".join(lines)
    try:
        answer = llm.chat([{"role": "system", "content": SYSTEM},
                           {"role": "user", "content": f"Context:\n\n{context}\n\nQuestion: {q.query}"}])
    except Exception as e:
        raise HTTPException(503, f"Ollama error: {e}") from e
    return {"query": q.query, "answer": answer, "conflicts": conflicts, "sources": results,
            "latency_sec": {"search": round(t1 - t0, 2), "detect": round(t2 - t1, 2),
                            "answer": round(time.time() - t2, 2)}}
