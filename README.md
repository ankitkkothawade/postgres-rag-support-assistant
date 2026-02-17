# PostgreSQL Support Copilot (RAG-Based)

Retrieval-augmented PostgreSQL support assistant providing citation-grounded answers with measurable evaluation and explicit abstention logic.

---

## Overview

PostgreSQL configuration and performance issues are often buried across long documentation pages and historical GitHub discussions.

Keyword search is noisy.  
Ungrounded LLMs hallucinate.

This system retrieves authoritative sources and generates answers only when supported by evidence.  
If sufficient evidence is not found, the system refuses to answer.

**Reliability > Fluency.**

---

## Key Design Principles

- Retrieve only from authoritative sources (official PostgreSQL docs + curated resolved GitHub issues)
- Cite every factual claim
- Apply retrieval thresholds before generation
- Explicit abstention when confidence is low
- Metrics-driven evaluation

---

## System Architecture

1. Corpus ingestion (PostgreSQL docs + selected GitHub issues)
2. Text chunking and embedding generation
3. Vector-based retrieval
4. Optional reranking
5. Grounded answer generation
6. Citation formatting
7. Confidence scoring and abstention logic

(Architecture diagram to be added in `/docs`)

---

## Evaluation

The system is evaluated on a curated dataset of PostgreSQL operational support questions.

### Success Criteria

- ≥ 80% correct supporting document retrieval
- 100% citation coverage for generated factual claims
- Correct abstention when answers are not supported by retrieved evidence
- Fully reproducible results via configuration (no hard-coded behavior)

### Example Metrics

| Metric        | Value |
|--------------|--------|
| source_hit@5 | TBD    |
| url_hit@5    | TBD    |
| Abstain Rate | TBD    |

All evaluation runs are reproducible using the evaluation pipeline in the `/evaluation` directory.

---

## Example Query

**Query**  
How do I terminate a blocking session?

**Expected Behaviour**
- Retrieve relevant documentation on lock monitoring and session termination
- Provide citation-grounded answer
- Refuse to answer if evidence threshold is not met

---

## In Scope

- PostgreSQL configuration and monitoring issues
- Evidence-backed operational troubleshooting
- Citation-grounded responses
- Safe failure behavior (explicit refusal when unsupported)

---

## Out of Scope

- SQL tutoring or syntax help
- Live database tuning or benchmarking
- Multi-turn conversational memory
- Speculative recommendations beyond retrieved sources
- Fine-tuning language models (initial version)

---

## Target Users

**Primary Users**
- Application developers
- Database administrators (DBAs)
- Platform / infrastructure engineers

**Secondary Users**
- Support engineers / SREs handling repeated PostgreSQL-related incidents

This system is intentionally narrow in scope to maximise reliability.

---

## Project Status

🚧 Active development  

Current milestone:
- Retrieval pipeline refinement
- Evaluation harness implementation

Next milestone:
- Confidence scoring calibration
- Explicit abstention threshold optimisation
- Failure mode documentation

---

## Tech Stack

- Python
- Retrieval-Augmented Generation (RAG)
- Vector embeddings
- PostgreSQL documentation corpus
- GitHub issue ingestion
- Evaluation harness for retrieval metrics

---

## Why This Project Exists

This project mirrors real-world ML and LLM system constraints:

- Incomplete and noisy documentation
- High cost of incorrect answers in production
- Need for traceability and evidence in support systems

The focus is on retrieval quality, evaluation rigor, and safe failure behavior — not conversational fluency.

---

## License

To be defined.
