"""Smoke test of the stage-2 models on 10 sentence pairs.

Usage (repository root, .venv active, Ollama running):
    python stage-2\\eval\\test_models.py
"""
import json
import os
import time

import numpy as np
import requests
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434")
HERE = os.path.dirname(os.path.abspath(__file__))
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# (sentence A, sentence B, conflict 1/0, class)
PAIRS = [
    ("Marie Curie was born on 7 November 1867 in Warsaw.",
     "Marie Curie was born on 7 November 1869 in Warsaw.", 1, "contradiction (date)"),
    ("The Eiffel Tower is 330 metres tall.",
     "The Eiffel Tower is 300 metres tall.", 1, "contradiction (number)"),
    ("The novel was written by Leo Tolstoy.",
     "The novel was written by Fyodor Dostoevsky.", 1, "contradiction (name)"),
    ("The bridge is open to cars.",
     "The bridge is not open to cars.", 1, "contradiction (negation)"),
    ("As of 2020, the city had a population of 1.2 million.",
     "As of 2025, the city had a population of 1.4 million.", 0, "temporal update"),
    ("The company was founded in 1998 by two students.",
     "Two students founded the company in 1998.", 0, "paraphrase"),
    ("The river flows through three countries.",
     "The river flows through three countries and is 1,200 km long.", 0, "partial overlap"),
    ("The museum opens at 9 a.m. on weekdays.",
     "Penguins live mostly in the Southern Hemisphere.", 0, "unrelated"),
    ("Moscow is the capital of Russia.",
     "The capital of Russia is Moscow.", 0, "paraphrase"),
    ("The film received three Oscar nominations.",
     "The film received five Oscar nominations.", 1, "contradiction (number)"),
]

PROMPT = ("Decide whether the two sentences contradict each other: they state incompatible facts "
          "about the same thing at the same time. A value that changed over time with different dates, "
          "extra details, paraphrases and unrelated sentences are NOT contradictions.\n"
          'Answer ONLY with JSON: {{"conflict": true}} or {{"conflict": false}}.\n\n'
          "Sentence A: {a}\nSentence B: {b}")


def nli_scores():
    name = "MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli"
    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(name).to(DEVICE).eval()
    c = [i for i, l in model.config.id2label.items() if l.lower().startswith("contra")][0]
    out = []
    with torch.no_grad():
        for a, b, *_ in PAIRS:
            enc = tok([a, b], [b, a], return_tensors="pt", padding=True, truncation=True).to(DEVICE)
            p = torch.softmax(model(**enc).logits, -1)[:, c]
            out.append(float(p.max()))  # max over both directions
    return out


def minicheck_scores():
    from minicheck.minicheck import MiniCheck
    scorer = MiniCheck(model_name="flan-t5-large", cache_dir=os.path.join(HERE, "ckpts"))
    _, probs, _, _ = scorer.score(docs=[a for a, *_ in PAIRS], claims=[b for _, b, *_ in PAIRS])
    return [float(p) for p in probs]


def bge_cosines():
    texts = [t for a, b, *_ in PAIRS for t in (a, b)]
    r = requests.post(f"{OLLAMA}/api/embed", json={"model": "bge-m3", "input": texts}, timeout=600)
    r.raise_for_status()
    v = np.asarray(r.json()["embeddings"], dtype=np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return [float(v[2 * i] @ v[2 * i + 1]) for i in range(len(PAIRS))]


def llm_answers(model="qwen3.5:9b"):
    out = []
    for a, b, *_ in PAIRS:
        r = requests.post(f"{OLLAMA}/api/generate",
                          json={"model": model, "prompt": PROMPT.format(a=a, b=b), "format": "json",
                                "stream": False, "think": False,
                                "options": {"temperature": 0, "num_predict": 30}}, timeout=600)
        r.raise_for_status()
        try:
            v = json.loads(r.json()["response"]).get("conflict")
            out.append(1 if v is True or str(v).lower() == "true" else 0)
        except Exception:
            out.append(-1)  # invalid JSON
    return out


if __name__ == "__main__":
    print(f"device: {DEVICE} ({torch.cuda.get_device_name(0) if DEVICE == 'cuda' else 'CPU'})\n")
    results, times = {}, {}
    for key, fn in [("nli_p_contra", nli_scores), ("minicheck_p_supported", minicheck_scores),
                    ("bge_m3_cosine", bge_cosines), ("qwen35_conflict", llm_answers)]:
        print(f"running {key} ...", flush=True)
        try:
            t0 = time.time()
            results[key] = fn()
            times[key] = time.time() - t0
            print(f"  ok, {times[key]:.1f} s for {len(PAIRS)} pairs")
        except Exception as e:
            results[key], times[key] = None, None
            print(f"  FAILED: {type(e).__name__}: {e}")

    print("\n #  expected  class                     NLI    MiniCk  cosine  qwen3.5")
    for i, (a, b, y, kind) in enumerate(PAIRS):
        f = lambda k, fmt: (fmt % results[k][i]) if results.get(k) else "  -  "
        print(f"{i + 1:2d}  {y:^8d}  {kind:24s}  {f('nli_p_contra', '%.2f')}   {f('minicheck_p_supported', '%.2f')}"
              f"    {f('bge_m3_cosine', '%.2f')}    {f('qwen35_conflict', '%d')}")

    y = [p[2] for p in PAIRS]
    if results.get("nli_p_contra"):
        hits = sum((p >= 0.5) == bool(t) for p, t in zip(results["nli_p_contra"], y))
        print(f"\nNLI (threshold 0.5) correct on {hits}/10 pairs")
    if results.get("qwen35_conflict"):
        ans = results["qwen35_conflict"]
        print(f"qwen3.5 correct on {sum(a == t for a, t in zip(ans, y))}/10 pairs, invalid JSON: {ans.count(-1)}")
    print("\nmodels working:", {k: v is not None for k, v in results.items()})
    json.dump({"pairs": PAIRS, "results": results, "seconds": times, "device": DEVICE},
              open(os.path.join(HERE, "test_models_results.json"), "w", encoding="utf-8"), indent=2)
    print("saved stage-2/eval/test_models_results.json")