# Retrieval benchmark

Run `python -m app.retrieval_eval --k 4 --runs 5` from the `backend` directory while connected to a disposable PostgreSQL database with pgvector. The runner uses a temporary table and a partial HNSW index, so it does not add records to the application tables. It prints JSON containing quality, latency and index-plan evidence.

The fixed-seed dataset has 1,600 synthetic vectors in 16 dimensions. The queried account owns 800 vectors. The other owner has intentionally closer distractors. Eight queries each have four labeled relevant rows. Each query receives one warm-up and five timed database round trips. The runner checks returned ownership, cosine rank and the query plan. It forces index consideration for the approximate run because the table is small.

| Observed run | Strategy | Recall@4 | Precision@4 | MRR@4 | Median ms | p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| V2 streaming milestone, disposable PostgreSQL | Exact owner-first | 1.00 | 1.00 | 1.00 | 1.642 | 2.121 |
| V2 streaming milestone, disposable PostgreSQL | Owner-partial HNSW | 1.00 | 1.00 | 1.00 | 1.268 | 1.787 |
| User-provided local transcript, Python 3.12.3 | Exact owner-first | 1.00 | 1.00 | 1.00 | 1.596 | 2.089 |
| User-provided local transcript, Python 3.12.3 | Owner-partial HNSW | 1.00 | 1.00 | 1.00 | 1.292 | 1.752 |

| Final verification, Windows host to Docker pgvector 0.8.7 | Exact owner-first | 1.00 | 1.00 | 1.00 | 10.225 | 18.319 |
| Final verification, Windows host to Docker pgvector 0.8.7 | Owner-partial HNSW | 1.00 | 1.00 | 1.00 | 8.024 | 18.224 |

PostgreSQL reported HNSW use on each approximate run and no HNSW use in the corresponding exact run. The Docker-host verification ran alongside the container build. It used a different execution environment from the earlier runs, so the timings should not be treated as a regression measurement.

**Interpretation.** Recall is the fraction of all labeled items retrieved. Precision is the fraction of result slots that are relevant. MRR measures how early the first relevant item appears. This small synthetic set has deliberately clear relevance labels. The timing includes the database round trip and excludes embeddings, model generation, ingestion, and concurrent workload effects. The application's embeddings have 384 dimensions, and its live path uses exact owner-first ranking. These runs do not establish a production speedup or real-document relevance.

Find setup, expected outputs, SQL checks and troubleshooting in [TESTING.md](TESTING.md#10-benchmark).
