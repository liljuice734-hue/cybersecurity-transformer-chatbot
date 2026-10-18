import argparse
import hashlib
import json
import os
import uuid
from pathlib import Path
from .config import load_settings, resolve, write_json
from .ingest import load_manifest, extract_book
from .chunk import chunk_page
from .embeddings import Embedder


def _build(cfg, allow_partial=False):
    import faiss
    if cfg["minimum_books"] >= 15 and cfg["group_id"] == "REPLACE_WITH_GROUP_ID":
        raise ValueError("Set the coordinator-approved group_id before building the approved corpus")
    development = cfg.get("mode", "submission") == "development"
    if allow_partial and not development:
        raise ValueError("Partial indexing is for development only; record approved extraction exceptions and PDF-hash-bound page reviews for submission")
    books = load_manifest(resolve(cfg["manifest"]), cfg["minimum_books"], require_approval=not development)
    print("Loading the pinned embedding model...", flush=True)
    embedder = Embedder(cfg["embedding"])
    if cfg["chunk_tokens"] + 2 > embedder.max_tokens:
        raise ValueError("Chunk size exceeds embedding model limit")
    passages, reports, errors = [], [], []
    hashes = set()
    for number, book in enumerate(books, 1):
        print(f'Processing PDF {number}/{len(books)}: {book["path"]}', flush=True)
        try:
            pages, report = extract_book(book, cfg["group_id"], cfg["subject"])
            if report["sha256"] in hashes:
                raise ValueError("Duplicate PDF content under different book IDs")
            hashes.add(report["sha256"])
            reports.append(report)
            if any(not item.get("reviewed", False) for item in report["issues"]) and not allow_partial:
                errors.append({"book_id": book["book_id"], "error": "Review low-text pages; run OCR if needed"})
                continue
            for page in pages:
                passages.extend(chunk_page(page, embedder.tokenizer, cfg["chunk_tokens"], cfg["overlap_tokens"]))
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append({"book_id": book["book_id"], "error": str(exc)})
    folder = resolve(cfg["index_dir"])
    write_json(folder.parent / "ingestion_report.json", {"books": reports, "errors": errors,
               "partial_allowed": allow_partial})
    if errors or not passages:
        raise ValueError("Ingestion failed; inspect ingestion_report.json. Existing index was preserved.")
    print(f"Encoding {len(passages)} passages and building the FAISS index...", flush=True)
    vectors = embedder.encode([p["text"] for p in passages])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    # Publish a new immutable generation, then atomically switch the pointer.
    generation = uuid.uuid4().hex
    target = folder / generation
    target.mkdir(parents=True)
    write_json(target / "passages.json", passages)
    faiss.write_index(index, str(target / "vectors.faiss"))
    write_json(target / "metadata.json", {"settings": cfg, "books": reports,
               "passage_count": len(passages), "partial": allow_partial,
               "passages_sha256": hashlib.sha256((target / "passages.json").read_bytes()).hexdigest(),
               "vectors_sha256": hashlib.sha256((target / "vectors.faiss").read_bytes()).hexdigest()})
    pointer = folder / "CURRENT.tmp"
    pointer.write_text(generation, encoding="utf-8")
    os.replace(pointer, folder / "CURRENT")
    return {"books": len({r.get("work_id", r["book_id"]) for r in reports}), "pdf_files": len(reports), "passages": len(passages), "generation": generation}


def build(cfg, allow_partial=False):
    from filelock import FileLock
    folder = resolve(cfg["index_dir"])
    folder.mkdir(parents=True, exist_ok=True)
    with FileLock(str(folder / "semantic-build.lock"), timeout=0):
        return _build(cfg, allow_partial)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config")
    parser.add_argument("--allow-partial", action="store_true", help="Explicitly accept reviewed low-text pages")
    args = parser.parse_args()
    try:
        print(json.dumps(build(load_settings(args.config), args.allow_partial), indent=2))
    except Exception as exc:
        parser.exit(1, f"Index build failed: {exc}\n")


if __name__ == "__main__":
    main()
