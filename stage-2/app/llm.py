import requests

from . import config


def alive():
    try:
        return requests.get(f"{config.OLLAMA_URL}/api/tags", timeout=3).ok
    except requests.RequestException:
        return False


def embed(texts, batch=16):
    out = []
    for i in range(0, len(texts), batch):
        r = requests.post(f"{config.OLLAMA_URL}/api/embed",
                          json={"model": config.EMBED_MODEL, "input": texts[i:i + batch], "truncate": True}, timeout=300)
        r.raise_for_status()
        out += r.json()["embeddings"]
    return out


def chat(messages, max_tokens=400):
    r = requests.post(f"{config.OLLAMA_URL}/api/chat",
                      json={"model": config.LLM_MODEL, "messages": messages, "stream": False, "think": False,
                            "options": {"temperature": 0.2, "num_predict": max_tokens}}, timeout=600)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()
