from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.orchestrator import run_research
from app.services.index_service import load_query_engine


async def evaluate_retrieval(question: str, expected_source: str | None) -> dict:
    """Check if the expected source appears in the top-k retrieved nodes."""
    if expected_source is None:
        return {"skipped": True}

    query_engine = load_query_engine()
    response = query_engine.query(question)
    retrieved_files = {n.metadata.get("file_name") for n in response.source_nodes}

    hit = expected_source in retrieved_files
    return {
        "expected_source": expected_source,
        "retrieved_files": sorted(retrieved_files),
        "hit": hit,
    }


async def run_evaluation() -> None:
    dataset_path = Path("tests/eval_dataset.jsonl")
    records = [json.loads(line) for line in dataset_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    total = len(records)
    hits = 0
    results = []

    for record in records:
        question = record["question"]
        expected_source = record.get("expected_source")

        retrieval_result = await evaluate_retrieval(question, expected_source)
        if retrieval_result.get("hit"):
            hits += 1

        results.append({
            "id": record["id"],
            "question": question,
            "retrieval": retrieval_result,
        })
        print(f"[{record['id']}] hit={retrieval_result.get('hit')} - {question}")

    evaluable = sum(1 for r in records if r.get("expected_source") is not None)
    hit_rate = (hits / evaluable * 100) if evaluable else 0

    print(f"\n=== Retrieval Hit Rate: {hits}/{evaluable} ({hit_rate:.1f}%) ===")

    Path("reports").mkdir(exist_ok=True)
    Path("reports/eval_results.json").write_text(
        json.dumps({"results": results, "hit_rate": hit_rate}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    asyncio.run(run_evaluation())