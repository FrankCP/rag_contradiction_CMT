import hashlib
import json
import re

from . import config


def load():
    with config.KB_FILE.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-ZА-ЯЁ0-9\"«])", text) if len(s.strip()) > 20]


def split(text):
    parts, current = [], ""
    for s in sentences(text) or [text]:
        if current and len(current) + len(s) + 1 > config.CHUNK_SIZE:
            parts.append(current)
            current = s
        else:
            current = f"{current} {s}".strip()
    if current:
        parts.append(current)
    return parts


def chunks(docs):
    return [{"doc": d["id"], "title": d.get("title", d["id"]), "url": d.get("url", ""), "date": d.get("date", ""),
             "text": text} for d in docs for text in split(d["text"])]


def fingerprint():
    content = config.KB_FILE.read_bytes() if config.KB_FILE.exists() else b""
    return hashlib.md5(content + config.EMBED_MODEL.encode()).hexdigest()
