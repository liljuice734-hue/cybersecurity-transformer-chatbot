"""Folder-change detection and atomic local-library refresh."""
import json
import threading
from filelock import FileLock, Timeout
from pathlib import Path
from .config import ROOT, resolve
from .prepare import prepare
from .offline import build_offline

_lock = threading.Lock()
_snapshots = {}


def folder_snapshot(cfg):
    files = []
    for path in sorted((ROOT / "data/books").glob("*.pdf")):
        stat = path.stat()
        files.append((path.name, stat.st_size, stat.st_mtime_ns))
    manifest = resolve(cfg["manifest"])
    stamp = manifest.stat().st_mtime_ns if manifest.exists() else 0
    return tuple(files), stamp


def sync_library(cfg, force=False):
    """No recompilation. New/changed/deleted files refresh the offline index.

    Submission manifests remain explicit. PDF contents never leave this process.
    """
    if cfg.get("mode") != "development":
        return False
    key = str(resolve(cfg["manifest"])) + json.dumps({k: cfg[k] for k in ("group_id", "subject", "minimum_books")}, sort_keys=True)
    snapshot = folder_snapshot(cfg)
    if not force and _snapshots.get(key) == snapshot:
        return False
    if not _lock.acquire(blocking=False):
        return False
    try:
        lock_path = resolve(cfg["index_dir"]).parent / "library-sync.lock"
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(str(lock_path), timeout=0):
            # Serialize refreshes across browser sessions and launcher processes.
            if not force and _snapshots.get(key) == snapshot:
                return False
            books = prepare(cfg)
            build_offline(cfg, books, force=force)
            _snapshots[key] = folder_snapshot(cfg)
            return True
    except Timeout:
        return False  # Another process is refreshing; keep the current index.
    finally:
        _lock.release()


def distinct_books(reports):
    return len({b.get("work_id", b["book_id"]) for b in reports})


_semantic_jobs = {}
_semantic_status = {}


def semantic_ready(cfg):
    from .launch import needs_rebuild
    manifest = resolve(cfg["manifest"])
    try:
        books = json.loads(manifest.read_text(encoding="utf-8"))
        return not needs_rebuild(cfg, books)
    except (OSError, ValueError, KeyError):
        return False


def ensure_semantic_index(cfg):
    """A background rebuild never blocks access to the freshly synced notes."""
    if not cfg.get("library", {}).get("auto_semantic", False):
        return ""
    key = str(resolve(cfg["index_dir"]))
    job = _semantic_jobs.get(key)
    if job is not None and job.is_alive():
        return "Semantic search is updating in the background; new notes are available now."
    if semantic_ready(cfg):
        return "Semantic search is up to date."
    from .config import cached_model_path
    if not cached_model_path(cfg["embedding"], embedding=True):
        return "Semantic search needs its embedding model; keyword search remains available."
    def rebuild():
        from .index import build
        try:
            build(cfg)
            _semantic_status[key] = "Semantic search is up to date."
        except Exception as exc:
            _semantic_status[key] = f"Semantic update pending: {exc}. Keyword search remains available."
    thread = threading.Thread(target=rebuild, name="semantic-library-refresh", daemon=True)
    _semantic_jobs[key] = thread
    thread.start()
    return "Semantic search is updating in the background; new notes are available now."
