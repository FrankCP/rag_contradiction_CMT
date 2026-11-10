# Literature search protocol (stage 2)

Date of search: 2026-11-10 (cluster 1)
Author: F.A. Carrasco Paulino

## Databases
- arXiv (cs.CL, cs.IR, cs.LG)
- ACL Anthology
- Semantic Scholar
- Google Scholar (citation chaining only)

## Period
2021–2026. Earlier work only if it is a dataset or method used directly (e.g. FEVER, TruthFinder).

## Queries
| Cluster | Query |
|---|---|
| 1. Knowledge conflicts | "knowledge conflict" AND ("retrieval-augmented" OR RAG) |
| 1 | ("inter-context conflict" OR "conflicting evidence" OR "conflicting sources") AND (LLM OR RAG) |
| 1 | "contradiction detection" AND (documents OR "multiple sources") |
| 1 | ("fact verification" OR "fact-checking") AND (grounding OR "claim verification") |
| 1 | "truth discovery" AND (conflicting OR sources) |
| 2. Knowledge graphs | (GraphRAG OR "graph-based RAG" OR "knowledge graph") AND retrieval |
| 2 | ("temporal knowledge graph" OR "knowledge update") AND (Wikidata OR "fact change") |
| 2 | ("claim extraction" OR "atomic facts") AND LLM |
| 3. Calibration, multimodal | ("conformal prediction" OR "risk control") AND ("language model" OR RAG) |
| 3 | ("selective prediction" OR abstention) AND RAG |
| 3 | ("multimodal RAG" OR VideoRAG OR "video retrieval") AND (conflict OR grounding) |

## Inclusion criteria
- Proposes a method, dataset or evaluation for detecting, typing or resolving conflicts between sources, or a component of the pipeline (claims, matching, calibration, multimodal retrieval).
- Reports quantitative results.
- Peer-reviewed, or an arXiv preprint with code or data available.

## Exclusion criteria
- Only context–memory conflicts with no inter-source part.
- Model editing without a retrieval component.
- No English full text.

## Screening
1. Title and abstract.
2. Full text for the remaining papers.
3. Citation chaining from the included papers (one level back and forward).

## Fields extracted per paper
Task; data (size, source, licence); models; metrics and main results; conflict types covered; limitations relevant to this work.

## Log
| Date | Database | Query | Hits | After screening |
|---|---|---|---|---|
| 2026-11-10 | arXiv (title, 2021–2026) | "knowledge conflict" RAG | 6 | 1 |
| 2026-11-10 | arXiv (all fields, cs, 2021–2026) | "knowledge conflict" RAG | 44 | 9 |
| 2026-11-10 | Semantic Scholar (2021–2026, CS; first 10 by relevance) | inter-context conflict LLM | 2,710 | 1 (duplicate) |
| 2026-11-10 | Semantic Scholar (2021–2026, CS; first 10 by relevance) | "contradiction detection" sources | 352,000 | 5 (1 duplicate) |

Screening of large result sets covers the first page sorted by relevance.

## Included papers
### Cluster 1: knowledge conflicts and fact checking
- Khatri P. et al. Do We Need an LLM to Know Why Sources Conflict? Decision Models for Knowledge-Conflict Typing in RAG. arXiv:2610.36915, 2026.
- Wang C. et al. ConflictRAG: Detecting and Resolving Knowledge Conflicts in Retrieval Augmented Generation. arXiv:2605.17301, 2026.
- Lee J. et al. MAGIC: A Multi-Hop and Graph-Based Benchmark for Inter-Context Conflicts in Retrieval-Augmented Generation. EMNLP 2025 Findings. arXiv:2507.21544.
- Cattan A. et al. DRAGged into Conflicts: Detecting and Addressing Conflicting Sources in Search-Augmented LLMs. arXiv:2506.08500, 2025.
- Jia Y. et al. Benchmarking Multimodal Knowledge Conflict for Large Multimodal Models (MMKC-Bench). arXiv:2505.19509, 2025.
- Pham Q.H. et al. Who's Who: Large Language Models Meet Knowledge Conflicts in Practice. EMNLP 2024 Findings. arXiv:2410.15737.
- Hou Y. et al. WikiContradict: A Benchmark for Evaluating LLMs on Real-World Knowledge Conflicts from Wikipedia. NeurIPS 2024. arXiv:2406.13805.
- Mantravadi A. et al. Contragen: a Multi-Agent Generation Framework for Enterprise Contradictions Detection. IEEE ICDM Workshops, 2025.
- Mantravadi A. et al. LegalWiz: A Multi-Agent Generation Framework for Contradiction Detection in Legal Documents. arXiv:2510.03418, 2025.
- Makhervaks D., Gillis P., Radinsky K. Clinical Contradiction Detection. EMNLP 2023.
- Gokul V., Tenneti S., Nakkiran A. Contradiction Detection in RAG Systems: Evaluating LLMs as Context Validators for Improved Information Consistency. arXiv:2504.00180, 2025. (stage-1 source)
- Tang L., Laban P., Durrett G. MiniCheck: Efficient Fact-Checking of LLMs on Grounding Documents. EMNLP 2024. arXiv:2404.10774. (added by citation chaining)
- Su Z. et al. ConflictBank: A Benchmark for Evaluating Knowledge Conflicts in Large Language Models. NeurIPS 2024. arXiv:2408.12076. (abstract only: synthetic conflicts, used as a contrast)

### Cluster 2: knowledge graphs
- Liu S., Shang Y., Zhang X. TruthfulRAG: Resolving Factual-level Conflicts in Retrieval-Augmented Generation with Knowledge Graphs. AAAI 2026. arXiv:2511.10375.

### Cluster 3: calibration, abstention and multimodal
- Zhu X. et al. Trust or Abstain? A Self-Aware RAG Approach. arXiv:2605.18792, 2026.
- Popordanoska T., Li J., Blaschko M. Clash: a Benchmark for Cross-Modal Contradiction Detection. CVPR 2026.

### Optional (future work)
- Sharma N., Murray K., Xiao Z. Faux Polyglot: A Study on Information Disparity in Multilingual Large Language Models. NAACL 2025. arXiv:2407.05502.
- Pielka M. et al. A Linguistic Investigation of Machine Learning based Contradiction Detection Models: An Empirical Analysis and Future Perspectives. ICMLA 2022.
- Philip J. et al. A Temporal Multimodal Knowledge Graph-Based AI Assistant for Interactive Research Exploration and Contradiction Detection. IEEE conference, 2026.

## Excluded (main reasons)
- Context–memory conflicts only: TRACE, CoRect, Micro-Act, FaithfulRAG, Astute RAG, ParamMute, Context-DPO, Task Matters, Simulated Adoption, Regime-Aware Peer Specialization, context compliance study.
- Other topics: model editing, poisoning attacks (NeuroGenPoisoning, RAGShield), hallucination frameworks (HalluClean), unrelated domains (UAV scheduling, time series, security corpus, requirements engineering, intent-based networking).
- Before 2021: Lingam et al. 2018; Dragos 2017.
