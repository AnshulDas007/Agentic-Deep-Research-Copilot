"""Download and index only the papers in the reviewed demo manifest."""
import asyncio
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend._compat
from backend.ingestion.demo import indexed_counts, papers, verify_corpus
from backend.database import relational_db
from backend.ingestion.chunker import chunk_and_store
from backend.ingestion.document_loader import load_pdf


def download(identifier: str, target: Path) -> None:
    request = urllib.request.Request(
        f"https://arxiv.org/pdf/{identifier}", headers={"User-Agent": "research-copilot/1.0"}
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        data = response.read()
    if not data.startswith(b"%PDF"):
        raise ValueError(f"Expected a PDF for {target.name}")
    partial = target.with_suffix(".part")
    partial.write_bytes(data)
    partial.replace(target)


async def main() -> None:
    await relational_db.init_db()
    existing = await indexed_counts()
    directory = Path(os.environ["DEMO_DOCS_DIR"])
    directory.mkdir(parents=True, exist_ok=True)
    for name, identifier in papers().items():
        if name in existing:
            print(f"Verified {name}: {existing[name]} chunks", flush=True)
            continue
        target = directory / name
        if not target.exists():
            download(identifier, target)
        count = await chunk_and_store(load_pdf(str(target)), name)
        print(f"Indexed {name}: {count} chunks", flush=True)
    await verify_corpus()


if __name__ == "__main__":
    asyncio.run(main())
