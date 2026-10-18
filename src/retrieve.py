import hashlib
import json
import re
from .config import load_settings, resolve
from .embeddings import Embedder


class Retriever:
    def __init__(self, cfg, embedder=None):
        import faiss
        self.cfg = cfg
        folder = resolve(cfg["index_dir"])
        if not (folder / "CURRENT").is_file():
            raise FileNotFoundError("No index. Complete the manifest and run python -m src.index")
        generation = (folder / "CURRENT").read_text().strip()
        if not re.fullmatch(r"[a-f0-9]{32}", generation):
            raise ValueError("Invalid index generation")
        target = folder / generation
        self.metadata = json.loads((target / "metadata.json").read_text(encoding="utf-8"))
        built = self.metadata["settings"]
        for key in ("embedding", "group_id", "subject", "chunk_tokens", "overlap_tokens"):
            if built[key] != cfg[key]:
                raise ValueError(f"Index configuration changed ({key}); rebuild the index")
        for filename, key in (("passages.json", "passages_sha256"), ("vectors.faiss", "vectors_sha256")):
            if hashlib.sha256((target / filename).read_bytes()).hexdigest() != self.metadata[key]:
                raise ValueError(f"Corrupt index file: {filename}")
        self.passages = json.loads((target / "passages.json").read_text(encoding="utf-8"))
        self.index = faiss.read_index(str(target / "vectors.faiss"))
        if not self.passages or self.index.ntotal != len(self.passages):
            raise ValueError("Empty or mismatched index")
        if len({p["chunk_id"] for p in self.passages}) != len(self.passages):
            raise ValueError("Duplicate chunk identifiers")
        self.embedder = embedder or Embedder(cfg["embedding"])

    def retrieve(self, question: str, top_k: int = 5) -> list:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Enter a non-empty question")
        if len(question) > self.cfg["retrieval"]["max_question_chars"]:
            raise ValueError("Question is too long")
        if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
            raise ValueError("top_k must be a positive integer")
        vector = self.embedder.encode([question])
        if vector.shape[1] != self.index.d:
            raise ValueError("Embedding dimension differs from index; rebuild")
        scores, ids = self.index.search(vector, min(top_k, len(self.passages)))
        return [dict(self.passages[int(i)], score=float(s)) for s, i in zip(scores[0], ids[0]) if i >= 0]


_default = None


def retrieve(question: str, top_k: int = 5) -> list:
    """Coordinator-facing interface. Instantiate Retriever for custom configuration."""
    global _default
    if _default is None:
        _default = Retriever(load_settings())
    return _default.retrieve(question, top_k)
