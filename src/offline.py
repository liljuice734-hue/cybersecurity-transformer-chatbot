"""Explicit offline keyword search; not a replacement for Transformer evaluation."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from .config import resolve
from .ingest import load_manifest, extract_book
from .chunk import clean_text
from .citations import refusal, verify_quote

STOPWORDS = set("what which when where who why how is are was were the a an of to in on for and or does do can about explain describe me please compare comparison difference differences between simple terms work works fit using use notes give tell differ different you your want know exactly beginner beginners understanding combine combined combining evidence from book books note notes textbook textbooks source sources provided supplied according together ways".split())


def keywords(question):
    return list(dict.fromkeys(w for w in re.findall(r"\w+", question.lower()) if len(w) >= 3 and w not in STOPWORDS))[:30]


def word_forms(term):
    groups = [
        {"authorization", "authorisation"}, {"authorized", "authorised"},
        {"defense", "defence"}, {"organization", "organisation"}, {"behavior", "behaviour"},
        {"hash", "hashes", "hashing", "hashed"}, {"salt", "salts", "salted", "salting"},
        {"encrypt", "encryption", "encrypted", "encrypting"}]
    for group in groups:
        if term in group:
            return sorted(group)
    return [term]


def offline_path(cfg):
    return resolve(cfg["index_dir"]) / "offline.sqlite"


def build_offline(cfg, books, force=False):
    """Prepare page-local exact excerpts with a built-in SQLite FTS5 index."""
    manifest = resolve(cfg["manifest"])
    hashes = {b["book_id"]: hashlib.sha256((manifest.parent / b["path"]).read_bytes()).hexdigest() for b in books}
    signature = json.dumps({"schema": 2, "mode": cfg.get("mode", "submission"), "minimum_books": cfg["minimum_books"], "books": books, "hashes": hashes, "group_id": cfg["group_id"], "subject": cfg["subject"]}, sort_keys=True)
    target = offline_path(cfg)
    if target.exists() and not force:
        try:
            with sqlite3.connect(target) as db:
                if db.execute("SELECT signature FROM info").fetchone()[0] == signature:
                    return
        except (sqlite3.Error, TypeError, IndexError):
            pass
    cached_reports, cached_passages = {}, {}
    if target.exists():
        try:
            with sqlite3.connect(target) as db:
                old_signature, old_reports = db.execute("SELECT signature, reports FROM info").fetchone()
                if json.loads(old_signature).get("schema") == 2:
                    cached_reports = {r["book_id"]: r for r in json.loads(old_reports)}
                    for row in db.execute("SELECT metadata FROM passages"):
                        passage = json.loads(row[0])
                        cached_passages.setdefault(passage["book_id"], []).append(passage)
        except (sqlite3.Error, ValueError, TypeError):
            cached_reports, cached_passages = {}, {}
    passages, reports, errors = [], [], []
    seen = set()
    validated = load_manifest(manifest, cfg["minimum_books"], require_approval=cfg.get("mode", "submission") != "development", books=books)
    for book in validated:
        try:
            previous = cached_reports.get(book["book_id"])
            reuse = bool(previous and previous["sha256"] == hashes[book["book_id"]] and cached_passages.get(book["book_id"]))
            if reuse:
                report = dict(previous, issues=[dict(issue) for issue in previous["issues"]],
                              title=book["title"], work_id=book.get("work_id", book["book_id"]),
                              source_file=Path(book["path"]).name)
                reviewed = set(book.get("reviewed_low_text_pages", [])) if book.get("reviewed_pdf_sha256") == report["sha256"] else set()
                for issue in report["issues"]:
                    issue["reviewed"] = issue["page"] in reviewed
                pages = []
            else:
                pages, report = extract_book(book, cfg["group_id"], cfg["subject"])
            if any(not issue.get("reviewed") for issue in report["issues"]):
                raise ValueError("Low-text pages need review or OCR")
            if report["sha256"] in seen:
                raise ValueError("Duplicate PDF content; not counted twice")
            seen.add(report["sha256"])
        except (ValueError, OSError, RuntimeError) as exc:
            if cfg.get("mode", "submission") != "development":
                raise
            errors.append({"file": book["path"], "error": str(exc)})
            continue
        reports.append(report)
        if reuse:
            updates = {k: book[k] for k in ("title", "author", "edition")}
            updates.update(group_id=cfg["group_id"], subject=cfg["subject"], source_file=Path(book["path"]).name,
                           work_id=book.get("work_id", book["book_id"]), source_kind=book.get("source_kind", "book"))
            passages.extend(dict(p, **updates) for p in cached_passages[book["book_id"]])
        for page in pages:
            text = clean_text(page["text"])
            words = list(re.finditer(r"\S+", text))
            for start in range(0, len(words), 150):
                end = min(start + 180, len(words))
                passage = dict(page, text=text[words[start].start():words[end-1].end()],
                               chunk_id=f'{page["book_id"]}_P{page["page"]}_K{start//150+1:02d}')
                passages.append(passage)
                if end == len(words):
                    break
    if not passages:
        raise ValueError("No readable books could be indexed. Review the PDFs and OCR requirements.")
    target.parent.mkdir(parents=True, exist_ok=True)
    # One transaction updates the local search database only after extraction succeeds.
    with sqlite3.connect(target) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DROP TABLE IF EXISTS passages")
        db.execute("DROP TABLE IF EXISTS info")
        db.execute("CREATE VIRTUAL TABLE passages USING fts5(text, metadata UNINDEXED)")
        db.execute("CREATE TABLE info(signature TEXT, reports TEXT, errors TEXT)")
        db.executemany("INSERT INTO passages(text,metadata) VALUES (?,?)", [(p["text"], json.dumps(p, ensure_ascii=False)) for p in passages])
        db.execute("INSERT INTO info VALUES (?,?,?)", (signature, json.dumps(reports), json.dumps(errors)))


class OfflineRetriever:
    def __init__(self, cfg):
        self.cfg = cfg
        self.path = offline_path(cfg)
        if not self.path.is_file():
            raise FileNotFoundError("No offline index. Run Start Chatbot.cmd first")
        with sqlite3.connect(self.path) as db:
            db.execute("BEGIN")  # Passage data and library metadata share one read snapshot.
            signature = json.loads(db.execute("SELECT signature FROM info").fetchone()[0])
            for key in ("group_id", "subject", "minimum_books"):
                if signature.get(key) != cfg[key]:
                    raise ValueError("Library configuration changed. Refresh or rebuild this library before use")
            if signature.get("mode", "submission") != cfg.get("mode", "submission"):
                raise ValueError("Testing and submission libraries cannot be interchanged")
            if cfg.get("mode", "submission") == "submission":
                load_manifest(resolve(cfg["manifest"]), cfg["minimum_books"], require_approval=True)
            self.passages = [json.loads(row[0]) for row in db.execute("SELECT metadata FROM passages")]
            reports = json.loads(db.execute("SELECT reports FROM info").fetchone()[0])
            try:
                errors = json.loads(db.execute("SELECT errors FROM info").fetchone()[0])
            except sqlite3.OperationalError:
                errors = []
        self.metadata = {"books": reports, "partial": bool(errors), "errors": errors}

    def retrieve(self, question: str, top_k: int = 5) -> list:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Enter a non-empty question")
        if len(question) > self.cfg["retrieval"]["max_question_chars"]:
            raise ValueError("Question is too long")
        if type(top_k) is not int or top_k < 1:
            raise ValueError("top_k must be a positive integer")
        terms = keywords(question)
        if not terms:
            return []
        expression = " OR ".join("(" + " OR ".join('"' + form + '"' for form in word_forms(term)) + ")" for term in terms)
        with sqlite3.connect(self.path) as db:
            exclude = "" if {"references", "bibliography"} & set(terms) else " AND COALESCE(json_extract(metadata, '$.source_kind'), 'book') != 'bibliography' AND COALESCE(json_extract(metadata, '$.source_file'), '') NOT LIKE '%-refs.pdf'"
            rows = db.execute("SELECT metadata FROM passages WHERE passages MATCH ?" + exclude + " ORDER BY bm25(passages) LIMIT ?", (expression, top_k)).fetchall()
        results = []
        for row in rows:
            passage = json.loads(row[0])
            text_words = set(re.findall(r"\w+", passage["text"].lower()))
            coverage = sum(bool(set(word_forms(term)) & text_words) for term in terms) / len(terms)
            results.append(dict(passage, score=coverage, score_kind="keyword coverage"))
        return results


class OfflineAssistant:
    def __init__(self, retriever):
        self.retriever = retriever
        self.stored = {p["chunk_id"]: p for p in retriever.passages}
        self.generator = None

    def ask(self, question):
        passages = self.retriever.retrieve(question, self.retriever.cfg["retrieval"]["top_k"])
        if not passages or passages[0]["score"] < self.retriever.cfg["retrieval"]["min_score"]:
            return refusal(), passages
        # An excerpt, not a generated/synthesized answer. The UI states this explicitly.
        return verify_quote(passages[0]["text"], [passages[0]], self.stored), passages
