"""Evaluate owner-scoped pgvector search on a reproducible temporary corpus."""

import argparse
import json
import random
from statistics import mean, median
from time import perf_counter

from sqlalchemy import text

from app.database import engine

OWNER = 1
TOPICS = 8
RELEVANT_PER_TOPIC = 4
DIMENSIONS = 16


def relevance_at_k(ranked, relevant, k):
    if k < 1:
        raise ValueError("k must be positive")
    hits = set(ranked[:k]) & relevant
    reciprocal_rank = next((1 / rank for rank, item in enumerate(ranked[:k], 1) if item in relevant), 0)
    return {
        "recall": len(hits) / len(relevant) if relevant else 0,
        "precision": len(hits) / k,
        "reciprocal_rank": reciprocal_rank,
    }


def synthetic_corpus():
    rng = random.Random(2026)
    rows, queries = [], []
    for topic in range(TOPICS):
        ideal = [float(axis == topic) for axis in range(DIMENSIONS)]
        relevant = set()
        for offset in range(100):
            row_id = 100 * topic + offset
            if offset < RELEVANT_PER_TOPIC:
                relevant.add(row_id)
            noise = 0.025 if offset < RELEVANT_PER_TOPIC else 0.35
            embedding = [value + rng.uniform(-noise, noise) for value in ideal]
            rows.append({"id": row_id, "owner": OWNER, "embedding": str(embedding)})
            rows.append({"id": row_id + 1000, "owner": 2, "embedding": str(ideal)})
        queries.append((str(ideal), relevant))
    return rows, queries


EXACT = """
WITH owned AS MATERIALIZED (
    SELECT id, owner_id, embedding FROM pg_temp.nexus_eval WHERE owner_id = 1
)
SELECT id, owner_id FROM owned ORDER BY embedding <=> CAST(:embedding AS vector), id LIMIT :k
"""
APPROXIMATE = """
SELECT id, owner_id FROM pg_temp.nexus_eval
WHERE owner_id = 1 ORDER BY embedding <=> CAST(:embedding AS vector) LIMIT :k
"""


def measure(db, sql, queries, k, runs):
    latencies, metrics = [], []
    for embedding, relevant in queries:
        parameters = {"embedding": embedding, "k": k}
        db.execute(text(sql), parameters).all()  # Warm up each query.
        for _ in range(runs):
            start = perf_counter()
            rows = db.execute(text(sql), parameters).all()
            latencies.append((perf_counter() - start) * 1000)
            if any(owner != OWNER for _, owner in rows):
                raise AssertionError("Retrieval returned another owner's row")
        metrics.append(relevance_at_k([item for item, _ in rows], relevant, k))
    plan = list(db.scalars(text("EXPLAIN " + sql), {"embedding": queries[0][0], "k": k}))
    return {
        "recall_at_k": mean(result["recall"] for result in metrics),
        "precision_at_k": mean(result["precision"] for result in metrics),
        "mrr_at_k": mean(result["reciprocal_rank"] for result in metrics),
        "median_ms": round(median(latencies), 3),
        "p95_ms": round(sorted(latencies)[int(0.95 * (len(latencies) - 1))], 3),
        "hnsw_in_plan": any("nexus_eval_owner_hnsw" in line for line in plan),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--runs", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.k <= 40 or not 1 <= args.runs <= 100:
        parser.error("Use 1?40 for k and 1?100 for runs")
    rows, queries = synthetic_corpus()
    with engine.begin() as db:
        db.execute(text(f"""
            CREATE TEMP TABLE nexus_eval (id integer, owner_id integer, embedding vector({DIMENSIONS}))
            ON COMMIT DROP
        """))
        db.execute(text("INSERT INTO pg_temp.nexus_eval VALUES (:id, :owner, CAST(:embedding AS vector))"), rows)
        db.execute(text("""
            CREATE INDEX nexus_eval_owner_hnsw ON pg_temp.nexus_eval USING hnsw (embedding vector_cosine_ops)
            WHERE owner_id = 1
        """))
        db.execute(text("ANALYZE pg_temp.nexus_eval"))
        results = {
            "k": args.k, "queries": len(queries), "runs_per_query": args.runs,
            "rows": len(rows), "owner_rows": len(rows) // 2,
            "exact": measure(db, EXACT, queries, args.k, args.runs),
        }
        # The temporary corpus is deliberately small. Force consideration of the
        # owner-partial index to compare the intended approximate execution path.
        db.execute(text("SET LOCAL enable_seqscan = off"))
        results["owner_partial_hnsw"] = measure(db, APPROXIMATE, queries, args.k, args.runs)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
