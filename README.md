# PostgreSQL Support Copilot (RAG-Based)

## Problem Statement

PostgreSQL users and support teams struggle to quickly resolve configuration, performance, and error-related issues because relevant knowledge is scattered across long documentation pages and historical issue discussions.

Traditional keyword-based search often returns too many irrelevant results, forcing users to manually sift through documentation or forum threads. Large Language Models (LLMs) used without grounding frequently hallucinate answers or provide outdated advice, which is unacceptable in a production support context.

This project addresses the gap by building a retrieval-augmented assistant that answers PostgreSQL questions using verifiable, authoritative sources.

---



## In Scope

This system will:

- Answer PostgreSQL-related questions using:
  - Official PostgreSQL documentation
  - Resolved GitHub issues containing maintainer explanations
- Use retrieval-augmented generation (RAG) to ground responses in real source material
- Provide citations for every factual claim
- Refuse to answer when relevant evidence is not found

The focus is on correctness, traceability, and safe failure behavior.

---

## Out of Scope

This system will **not**:

- Write SQL queries from scratch
- Perform database administration or automation
- Support multi-turn conversational memory
- Speculate beyond retrieved source material
- Perform live database benchmarking or tuning
- Fine-tune language models in the initial version

These exclusions are deliberate to avoid unreliable or misleading behavior.

---

## Target Users

### Primary User

PostgreSQL users, including:
- Application developers
- Database administrators (DBAs)
- Platform / infrastructure engineers

Common problems faced:
- Slow or hanging queries
- Connection and resource exhaustion errors
- Configuration uncertainty
- Ambiguous or poorly explained error messages

### Secondary User

Support engineers / SREs who:
- Handle repeated PostgreSQL-related tickets
- Need fast, evidence-backed answers
- Must reduce time spent searching documentation and past issues

**This system is intentionally not designed for a general audience.  
A narrow, well-defined user improves reliability and credibility.**

---

## Success Criteria

The project is considered successful if:

- At least **80% of evaluation questions retrieve the correct supporting documents**
- All generated answers include valid citations to source documents
- The system correctly abstains when answers are not present in the knowledge base
- All results are reproducible via configuration (no hard-coded behavior)

Metrics-driven evaluation is mandatory.  
A system without measurable success criteria is treated as a prototype, not a product.

---

## Non-Goals

- Building a general-purpose chatbot
- Maximizing answer verbosity
- Optimizing for engagement over accuracy

The primary objective is **reliability in a support setting**, not conversational fluency.

---

## Why This Project Exists

This project is designed to mirror real-world ML and LLM system constraints:
- Incomplete knowledge
- Noisy historical data
- High cost of incorrect answers

The emphasis is on retrieval quality, evaluation, and failure handling rather than prompt engineering alone.
