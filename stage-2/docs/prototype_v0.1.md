# Prototype v0.1

Contradiction-aware RAG over Wikipedia revision pairs (stage 2, milestone MS1).

## 1. Requirements

- Docker Desktop.
- Ollama running on the host.
- Ollama models: `qwen3.5:9b` and `bge-m3`.
- Prepared Wikipedia revision dataset.
- Python environment for dataset preparation and evaluation.

The dependency files serve different purposes:

| File | Purpose |
|---|---|
| `requirements.txt` | Direct application dependencies used by Docker. |
| `requirements-research.txt` | Preserved original research dependencies, including MiniCheck and CUDA-enabled PyTorch. |
| `requirements-docker-lock.txt` | Installed package versions from the validated Docker environment. |

The Docker dependency snapshot is retained for reproducibility but is not yet enforced by the Dockerfile. The original research environment may require a separate CUDA package index.

## 2. Dataset preparation

Run the following commands from the `stage-2` directory in Windows CMD, using the existing research environment.

The collected revision pairs must be available at `data/version-pairs/candidates_v2.jsonl`.

```cmd
set PAIRS_FILE=data\version-pairs\candidates_v2.jsonl
set APP_DATA=app\data_full
python -m app.make_demo_kb
python -m app.claims
python -m app.graph
```

The W4 prototype was developed and validated locally on
Windows using Docker Desktop and host-based Ollama inference.
Laboratory server deployment is currently deferred.

The generated data folder contains the knowledge base and linked claims used by the application.

Generated datasets and model checkpoints are excluded from Git and must be prepared or restored separately.

### W4 dataset snapshot

Recorded on 2026-12-02.

- Source file: `data/version-pairs/candidates_v2.jsonl`
- Candidate pairs: 512
- File size: 350,532 bytes
- Indexed knowledge chunks: 699
- Prepared dataset directory: `app/data_full/`
- Prepared dataset size: 7,490,611 bytes

SHA-256 fingerprint of `candidates_v2.jsonl`:

```
463bf0f50d913d1d8ed2f10aff03577f9d72ea7265f1ab7aad1fd2114993362d
```

The original candidate dataset and generated knowledge base are excluded from Git and must be preserved separately for exact experimental reproduction. Recollection and regeneration may produce different results.

## 3. Docker deployment

With Ollama running on the host, verify the installed models:

```cmd
ollama list
```

Build and launch the prototype:

```cmd
docker compose up --build -d
```

Verify the deployment:

```cmd
docker compose ps
curl http://localhost:8000/health
```

- Streamlit UI: http://localhost:8501
- FastAPI documentation: http://localhost:8000/docs
- API contract: `docs/api.md`

The optional containerized Ollama configuration is available through the `ollama` profile but was not used for the W4 validation.

```cmd
set OLLAMA_URL=http://ollama:11434
docker compose --profile ollama up --build
```

An alternative data folder can be selected using:

```cmd
set DATA_DIR=./app/data
```

The API and UI ports are published on all host interfaces by the current Compose configuration. The prototype is intended for controlled research use, not unrestricted public deployment.

## 4. Validated W4 configuration

Validation date: 2026-12-02.

| Component | Configuration |
|---|---|
| Prototype version | 0.1.0 |
| Indexed chunks | 699 |
| Matching | Graph |
| Retrieval | Hybrid |
| LLM | qwen3.5:9b |
| Embedding model | bge-m3 |
| NLI model | cross-encoder/nli-deberta-v3-base |
| Reranker | BAAI/bge-reranker-v2-m3 |
| Deployment | Docker Compose |
| Host inference | Ollama |
| GPU | NVIDIA RTX 3070 |
| Container PyTorch | CPU-only |

The application supports both hybrid retrieval and graph-enhanced Personalized PageRank retrieval. Hybrid retrieval is the default for the validated W4 deployment.

## 5. Evaluation

### Smoke tests

The smoke test checks API health, search, request validation, answer generation, source retrieval and response latency.

```cmd
python eval\smoke_test.py --url http://localhost:8000 --max-sec 180 --out eval\smoke_results_docker_new.json
```

An operational PASS does not imply correct contradiction classification.

### Retrieval comparison

Hybrid retrieval can be compared with hybrid retrieval plus Personalized PageRank over the claim graph.

```cmd
set APP_DATA=app\data_full
python eval\eval_retrieval.py
```

The evaluation runs without the API server but requires the prepared dataset and applicable model dependencies.

### Demonstration questions

`eval/demo_questions.json` contains 20 questions derived from annotation batch 1:

- 8 expected contradiction questions.
- 7 temporal update questions.
- 5 non-conflict questions.

Each question includes gold revision documents for evaluating retrieval and contradiction detection.

## 6. W4 validation results

The final Docker smoke test completed successfully with all operational checks passing.

| Metric | Result |
|---|---:|
| Operational question success | 20/20 (100%) |
| Retrieval hit rate | 19/20 (95%) |
| Mean response latency | 9.3 s |
| Minimum response latency | 7.6 s |
| Maximum response latency | 13.8 s |
| True positives | 5 |
| False positives | 5 |
| False negatives | 3 |
| True negatives | 7 |
| Binary classification accuracy | 60.0% |
| Conflict precision | 50.0% |
| Conflict recall | 62.5% |
| Conflict F1-score | 55.6% |
| Temporal updates incorrectly flagged | 5/7 |
| Ordinary non-conflict false alarms | 0/5 |

These are preliminary question-level results from the 20-question demonstration set. A positive prediction means that at least one conflict was flagged. They do not constitute a complete claim-level evaluation or a definitive assessment of RQ1.

### Evaluation artifacts

- `eval/retrieval_results.json`: retrieval comparison.
- `eval/smoke_results.json`: earlier local smoke test.
- `eval/smoke_results_docker_hybrid.json`: initial Docker smoke test.
- `eval/smoke_results_docker_hybrid_v2.json`: final complete Docker smoke test.

The initial Docker evaluation returned an intermittent HTTP 500 error from Ollama's embedding endpoint for q02. The isolated retest succeeded, and the final full evaluation completed without HTTP errors. The underlying cause was not confirmed.

## 7. Known limitations

- Contradiction scores are not yet calibrated.
- Temporal updates can be incorrectly classified as contradictions.
- Overlapping text chunks can produce duplicate conflict candidates.
- Graph-based candidate selection may miss relevant disagreements.
- Generated answers can incorrectly attribute claims to retrieved passages.
- Ollama embedding failures are not yet handled robustly.
- Full taxonomy classification is not yet implemented.
- Video sources are not yet supported.
- Evaluation remains limited to annotation batch 1.
- Dependency snapshots are recorded but are not enforced during subsequent Docker builds.

## 8. Next development stage

The validated v0.1 implementation is retained as the W4 baseline.

Planned W5 improvements include annotation refinement, contradiction score calibration, temporal update handling, a versioned claim store, graph conflict deduplication and investigation of PPR retrieval improvements.

Additional robustness and answer-grounding improvements identified during deployment testing should be considered separately from the original research objectives.