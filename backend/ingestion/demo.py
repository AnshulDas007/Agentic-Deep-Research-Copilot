"""The demo is ready only when each paper has matching metadata and vectors."""

import os

from backend.settings import ROOT


def papers() -> dict[str, str]:
    manifest = ROOT / "scripts" / "demo_papers.txt"
    result = {}
    for line in manifest.read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            identifier, stem = line.split()
            result[stem + ".pdf"] = identifier
    if not result:
        raise ValueError("The demo paper list is empty.")
    return result


async def indexed_counts() -> dict[str, int]:
    from backend.database import relational_db, vector_db

    documents = await relational_db.list_documents()
    by_name = {}
    for doc in documents:
        by_name.setdefault(doc.filename, []).append(doc.chunk_count)
    expected = papers()
    public = os.getenv("DEMO_MODE") == "1"
    if public and by_name.keys() - expected.keys():
        raise ValueError("Unexpected documents in demo storage. Select fresh paired data paths.")
    collection = vector_db.get_or_create_collection()
    counts = {}
    for name in expected:
        rows = by_name.get(name, [])
        actual = len(collection.get(where={"source": name}, include=[])["ids"])
        if rows or actual:
            if rows != [actual] or actual <= 0:
                raise ValueError(f"Inconsistent index for {name}. Select fresh paired data paths and rebuild.")
            counts[name] = actual
    if public and sum(counts.values()) != collection.count():
        raise ValueError("Unexpected vectors in demo storage. Select fresh paired data paths.")
    return counts


async def verify_corpus() -> None:
    counts = await indexed_counts()
    missing = papers().keys() - counts.keys()
    if missing:
        raise ValueError(f"Index missing papers: {', '.join(sorted(missing))}")
