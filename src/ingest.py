"""Validated manifest loading and explicit PDF extraction diagnostics."""
import hashlib
import json
import re
from pathlib import Path
from .chunk import clean_text

REQUIRED = ("book_id", "title", "author", "edition", "path", "permission_basis")


def load_manifest(path, minimum_books=15, require_approval=True, books=None):
    path = Path(path)
    books = json.loads(path.read_text(encoding="utf-8")) if books is None else json.loads(json.dumps(books))
    if not isinstance(books, list) or len(books) < minimum_books:
        raise ValueError(f"Manifest requires at least {minimum_books} books")
    seen = set()
    for book in books:
        if any(not isinstance(book.get(k), str) or not book[k].strip() for k in REQUIRED):
            raise ValueError("Complete all manifest metadata and permission_basis")
        if require_approval and book.get("approved") is not True:
            raise ValueError(f'{book["book_id"]}: coordinator approval is not recorded')
        if not re.fullmatch(r"[A-Za-z0-9_-]+", book["book_id"]):
            raise ValueError("book_id must use letters, numbers, underscores or hyphens")
        if book["book_id"] in seen:
            raise ValueError("Duplicate book_id")
        seen.add(book["book_id"])
        pdf = Path(book["path"])
        book["resolved_path"] = str(pdf if pdf.is_absolute() else path.parent / pdf)
    if require_approval:
        distinct = {b.get("work_id") or (b["title"].casefold(), b["author"].casefold(), b["edition"].casefold()) for b in books}
        if len(distinct) < minimum_books:
            raise ValueError(f"Require {minimum_books} distinct approved books; separate chapters of one book count once")
    return books


def extract_book(book, group_id, subject):
    import fitz
    path = Path(book["resolved_path"])
    if not path.is_file():
        raise FileNotFoundError(f"Missing PDF: {path}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    reviewed = set(book.get("reviewed_low_text_pages", [])) if book.get("reviewed_pdf_sha256") == digest else set()
    pages, issues = [], []
    with fitz.open(path) as doc:
        if doc.needs_pass or not doc.is_pdf:
            raise ValueError(f"Unreadable or encrypted PDF: {path.name}")
        for i, page in enumerate(doc, 1):
            text = clean_text(page.get_text("text", sort=True))
            if len(text) < 40:
                issues.append({"page": i, "reason": "low_text_needs_review_or_OCR",
                               "characters": len(text), "reviewed": i in reviewed})
            if text:
                pages.append({k: book[k] for k in ("book_id", "title", "author", "edition")}
                             | {"group_id": group_id, "subject": subject, "page": i,
                                "page_label": page.get_label() or None, "text": text,
                                "source_file": path.name, "work_id": book.get("work_id", book["book_id"]),
                                "source_kind": book.get("source_kind", "book")})
    if not pages:
        raise ValueError(f"{path.name}: no extractable text; OCR is required")
    return pages, {"book_id": book["book_id"], "sha256": digest,
                   "issues": issues, "extracted_pages": len(pages), "source_file": path.name,
                   "title": book["title"], "work_id": book.get("work_id", book["book_id"])}
