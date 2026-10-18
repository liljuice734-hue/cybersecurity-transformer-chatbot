"""Single startup command: discover books, build when needed, then serve chat."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from .config import ROOT, load_settings, resolve


def needs_rebuild(cfg, books):
    folder = resolve(cfg["index_dir"])
    try:
        generation = (folder / "CURRENT").read_text().strip()
        if len(generation) != 32 or any(c not in "0123456789abcdef" for c in generation):
            return True
        metadata = json.loads((folder / generation / "metadata.json").read_text(encoding="utf-8"))
        built = metadata["settings"]
        for key in ("embedding", "group_id", "subject", "chunk_tokens", "overlap_tokens", "mode"):
            if cfg.get(key) != built.get(key):
                return True
        expected = {b["book_id"]: b["sha256"] for b in metadata["books"]}
        current = {}
        stored = json.loads((folder / generation / "passages.json").read_text(encoding="utf-8"))
        by_id = {p["book_id"]: p for p in stored}
        base = resolve(cfg["manifest"]).parent
        for book in books:
            current[book["book_id"]] = hashlib.sha256((base / book["path"]).read_bytes()).hexdigest()
            if any(book[k] != by_id.get(book["book_id"], {}).get(k) for k in ("title", "author", "edition")):
                return True
        if current != expected:
            return True
        for name, key in (("passages.json", "passages_sha256"), ("vectors.faiss", "vectors_sha256")):
            if hashlib.sha256((folder / generation / name).read_bytes()).hexdigest() != metadata[key]:
                return True
        return False
    except (OSError, ValueError, KeyError):
        return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--transformer", action="store_true", help="Build the Transformer index and download/check both models")
    args = parser.parse_args()
    os.chdir(ROOT)
    try:
        print("Checking Python environment...", flush=True)
        import fitz
        import streamlit
        cfg = load_settings()
        if cfg.get("mode") == "development":
            from .library import sync_library
            sync_library(cfg)
            books = json.loads(resolve(cfg["manifest"]).read_text(encoding="utf-8"))
            print(f"Local testing: {len({b.get('work_id', b['book_id']) for b in books})} distinct books in {len(books)} PDFs. Final submission requires 15 approved books.", flush=True)
        else:
            from .ingest import load_manifest
            books = load_manifest(resolve(cfg["manifest"]), cfg["minimum_books"])
        from .offline import build_offline
        print("Preparing offline book search...", flush=True)
        if cfg.get("mode") != "development":
            build_offline(cfg, books)
        if not args.transformer:
            print("Offline book search is ready. No model downloads are required.", flush=True)
        elif needs_rebuild(cfg, books):
            print("Building the search index. First run downloads the embedding model; please wait...", flush=True)
            from .index import build
            print(json.dumps(build(cfg), indent=2), flush=True)
        elif args.transformer:
            print("Search index is up to date.", flush=True)
        # Download/validate the generator before opening chat, so failures are visible here.
        if args.transformer:
            print("Checking the answer model (downloaded once, then cached)...", flush=True)
            from .generate import Generator
            generator = Generator(cfg["generation"])
            del generator
            print("Transformer models and index are ready. Choose Explain & combine notes in the sidebar.", flush=True)
        if not args.prepare_only:
            subprocess.run([sys.executable, "-m", "streamlit", "run", "src/app.py",
                            "--browser.gatherUsageStats=false", "--server.address=127.0.0.1"], cwd=ROOT, check=True)
    except Exception as exc:
        parser.exit(1, f"\nStartup failed: {exc}\nUse .venv311\\Scripts\\python.exe; check internet access for first model downloads.\n")


if __name__ == "__main__":
    main()
