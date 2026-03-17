# PostgreSQL Support Copilot (RAG-Based LLM System)

A retrieval-augmented LLM assistant for diagnosing PostgreSQL operational issues using authoritative documentation. The system generates evidence-grounded answers and abstains when confidence is low, prioritizing reliability over speculation.

---

## Overview

This project implements a production-style Retrieval-Augmented Generation (RAG) pipeline designed for reliability-critical support use cases.

It:
- Retrieves relevant PostgreSQL documentation using semantic search
- Re-ranks results based on query intent
- Assembles high-quality, filtered evidence
- Generates grounded answers using an LLM or deterministic logic
- Abstains when evidence is insufficient
- Verifies all outputs for correctness and structure

---

## System Architecture

User Query  
↓  
Query Rewrite  
↓  
Vector Retrieval (FAISS + MiniLM)  
↓  
Intent-Aware Reranking  
↓  
Confidence Gating  
↓  
Context Assembly  
↓  
Answer Generation (LLM / Deterministic)  
↓  
Answer Verification  

Design Principle:  
If evidence is weak → abstain instead of hallucinating

---

## Key Features

### Retrieval Engine
- SentenceTransformers embeddings (all-MiniLM-L6-v2)
- FAISS vector index
- Query rewriting for better recall
- Intent-aware reranking (planner, locks, timeouts)

### Evidence Assembly
- Deduplication by chunk
- Grouping by source URL
- Snippet filtering (removes navigation/noise)
- Context compression for efficient prompting

### Answer Generation
- Deterministic answers for canonical operational queries
- LLM-based answers grounded in retrieved evidence
- Strict citation-based response format

### Safety & Reliability
- Confidence thresholds (top score + score gap)
- Runtime-context detection (e.g., memory tuning)
- Structured abstention responses
- Canonical override for high-confidence operational intents

### Answer Verification
- Schema validation (ok vs abstain)
- Citation presence enforcement
- Output consistency checks
- Prevents unsupported or hallucinated answers

---

## Evaluation

### Retrieval Performance

Source Hit@5: 1.000  
URL Hit@5: 0.971  

- Improved from 0.929 → 0.971  
- Reduced failures from 5 → 2  
- Reduced weak cases to 1  

---

### End-to-End Answer Evaluation

Queries evaluated: 12  
Correct status rate: 1.000  
Verification pass rate: 1.000  

The system correctly:
- Answers when evidence is sufficient
- Abstains when runtime context is required or evidence is weak

---

## Example Outputs

Answerable Query:

postgres blocked query how to see blocking pid

Output:

Use the pg_locks view to inspect outstanding locks and identify blocking activity.

Source:
https://www.postgresql.org/docs/current/monitoring-locks.html

---

Safe Abstention:

what should I set work_mem to on my 64GB server with 500 connections

Output:

Abstain: requires workload-specific runtime context (queries, concurrency, memory usage)

---

## Demo (Run Locally)

Generate an answer:

python3 -m scripts.generate_answer --q "postgres blocked query how to see blocking pid" --out artifacts/generated_answers/demo.json

Verify the answer:

python3 -m scripts.verify_generated_answer --inp artifacts/generated_answers/demo.json

Run evaluation:

python3 -m scripts.eval_generated_answers

---
## Project Structure

- scripts/
  - retrieve.py
  - assemble_context.py
  - generate_answer.py
  - confidence.py
  - verify_generated_answer.py
  - eval_retrieval.py
  - eval_generated_answers.py

- artifacts/
  - index.faiss
  - metadata.jsonl
  - generated_answers/

- eval/
  - questions.jsonl
  - answer_queries.jsonl

---

## Tech Stack

- Python  
- FAISS  
- SentenceTransformers  
- OpenAI API  
- PostgreSQL documentation corpus  

---

## Key Learnings

- Retrieval quality directly impacts LLM correctness  
- Confidence gating is essential for real-world reliability  
- Deterministic fallbacks outperform LLMs for narrow operational queries  
- Evaluation pipelines are critical for measuring system performance  

---

## Future Improvements

- Multi-turn debugging workflows  
- Query log ingestion for context-aware responses  
- Deployment as a production API  
- Larger evaluation dataset  

---

## Summary

This project demonstrates a complete LLM system with:

- Measurable retrieval improvements (0.929 → 0.971)  
- Robust abstention and safety mechanisms  
- Verified answer generation (100% pass rate)  
- Reliable classification of answerable vs non-answerable queries  

Unlike typical chatbot projects, this system focuses on accuracy, evaluation, and reliability rather than just generation.