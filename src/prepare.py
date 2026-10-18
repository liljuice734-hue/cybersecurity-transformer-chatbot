"""Discover local PDFs for development without claiming coordinator approval."""
import argparse
import json
import hashlib
import re
from pathlib import Path
from .config import ROOT, load_settings, resolve, write_json


def work_identity(book):
    title = re.sub(r"\b(?:first|second|third|fourth|fifth|\d+(?:st|nd|rd|th)) edition\b", "", book["title"], flags=re.I)
    title = " ".join(re.findall(r"\w+", title.casefold()))
    edition = re.sub(r"\bedition\b", "", book["edition"], flags=re.I).strip().casefold()
    return title + "|" + book["author"].casefold() + "|" + edition


def prepare(cfg):
    import fitz
    if cfg.get("mode") != "development":
        raise ValueError("Automatic discovery is for local testing only; complete the approved manifest for submission")
    path = resolve(cfg["manifest"])
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    by_path = {b["path"]: b for b in previous}
    known_works = {work_identity(b): b["work_id"] for b in previous if b.get("work_id")}
    books = []
    for pdf in sorted((ROOT / "data/books").glob("*.pdf"), key=lambda p: p.name.casefold()):
        relative = str(pdf.relative_to(path.parent)).replace("\\", "/")
        if relative in by_path:
            book = by_path[relative]
        else:
            with fitz.open(pdf) as doc:
                metadata = doc.metadata or {}
            book = {"book_id": "LOCAL_" + hashlib.sha256(relative.encode()).hexdigest()[:12].upper(), "path": relative,
                    "title": metadata.get("title", "").strip() or pdf.stem,
                    "author": metadata.get("author", "").strip() or "Author not stated in PDF metadata; verify",
                    "edition": "Edition not stated in PDF metadata; verify", "isbn": None,
                    "approved": False, "permission_basis": "User-supplied PDF for local testing; verify permitted use before submission."}
        edition = re.search(r"\b(?:First|Second|Third|Fourth|Fifth|\d+(?:st|nd|rd|th)) Edition\b", book["title"], re.I)
        if edition and "not stated" in book["edition"]:
            book["edition"] = edition.group()
        identity = work_identity(book)
        book.setdefault("work_id", known_works.get(identity, "WORK_" + hashlib.sha256(identity.encode()).hexdigest()[:16]))
        known_works[identity] = book["work_id"]
        book["source_file"] = pdf.name
        for field, default in {"subject": cfg.get("subject", "Subject pending verification"), "publisher": None, "year": None,
                "source_url": None, "source_type": "PDF; text/scanned classification pending review",
                "permission_status": "Local processing basis recorded; coordinator approval pending",
                "processing_status": "pending"}.items():
            book.setdefault(field, default)
        if pdf.name.lower().endswith("-refs.pdf"):
            book["source_kind"] = "bibliography"
        books.append(book)
    if not books:
        raise ValueError("No PDF books found. Copy your PDFs into data/books and run Start Chatbot.cmd again")
    if books != previous:
        write_json(path, books)
    return books


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config")
    args = parser.parse_args()
    try:
        books = prepare(load_settings(args.config))
        print(f"Found {len(books)} local book(s). Coordinator approval is not implied.")
    except Exception as exc:
        parser.exit(1, f"Book discovery failed: {exc}\n")


if __name__ == "__main__":
    main()
