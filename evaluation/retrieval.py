"""Score standalone retrieval questions with the configured local paper index."""
import asyncio
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import backend._compat
from backend import settings
from backend.core.providers import get_embeddings
from backend.database.vector_db import similarity_search


async def main() -> None:
    hits = total = 0
    with (ROOT / "evaluation/questions.csv").open() as file:
        for row in csv.DictReader(file):
            if row["category"] not in {"direct", "conceptual", "cross-paper"}:
                continue
            vector = await get_embeddings().aembed_query(row["question"])
            passages = similarity_search(vector)["metadatas"][0]
            retrieved = {p["source"] for p in passages}
            expected = set(row["expected_source"].split("|"))
            hit = bool(expected & retrieved)
            print(row["id"], hit, ", ".join(f'{p["source"]} p.{p["page"]}' for p in passages))
            hits += hit
            total += 1
    print(f"Hit@5 (at least one expected paper): {hits}/{total}")


if __name__ == "__main__":
    asyncio.run(main())
