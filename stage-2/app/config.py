import os
from pathlib import Path

APP = Path(__file__).resolve().parent
DATA = Path(os.getenv("APP_DATA", APP / "data"))
KB_FILE = DATA / "knowledge.jsonl"
INDEX_FILE = DATA / "index.npz"
CLAIMS_FILE = DATA / "claims.jsonl"
LINKED_FILE = DATA / "claims_linked.jsonl"
LINKS_FILE = DATA / "links.json"
PAIRS_FILE = Path(os.getenv("PAIRS_FILE", APP.parent / "data" / "version-pairs" / "test_pairs.jsonl"))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen3.5:9b")
NLI_MODEL = os.getenv("NLI_MODEL", "cross-encoder/nli-deberta-v3-base")
RERANKER = os.getenv("RERANKER", "BAAI/bge-reranker-v2-m3")
TORCH_DEVICE = os.getenv("TORCH_DEVICE", "cpu")

CHUNK_SIZE = 500
CANDIDATES = 20
TOP_K = 5
RRF_K = 60

WORD_GATE = float(os.getenv("WORD_GATE", "0.10"))
COS_GATE = float(os.getenv("COS_GATE", "0.50"))
NLI_THRESHOLD = float(os.getenv("NLI_THRESHOLD", "0.05"))
MATCH = os.getenv("MATCH", "gates")
RETRIEVE = os.getenv("RETRIEVE", "hybrid")
ATTR_MERGE = float(os.getenv("ATTR_MERGE", "0.95"))
