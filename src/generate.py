from .citations import refusal
from .offline import keywords
from .questions import question_facets
from .synthesis import SynthesisGenerator as Generator


class Assistant:
    def __init__(self, retriever, generator=None):
        self.retriever = retriever
        self.generator = generator
        self.stored = {p["chunk_id"]: p for p in retriever.passages}

    def ask(self, question):
        top_k = self.retriever.cfg["retrieval"]["top_k"]
        passages = self.retriever.retrieve(question, min(50, max(20, top_k * 4)))
        by_id = {p["chunk_id"]: i for i, p in enumerate(passages)}
        for part in question_facets(question):
            if not keywords(part):
                continue
            for passage in self.retriever.retrieve(part, max(8, top_k)):
                if passage["chunk_id"] in by_id:
                    i = by_id[passage["chunk_id"]]
                    if passage["score"] > passages[i]["score"]:
                        passages[i] = passage
                else:
                    by_id[passage["chunk_id"]] = len(passages)
                    passages.append(passage)
        include_bibliography = bool({"references", "bibliography"} & set(keywords(question)))
        relevant = [p for p in passages if p["score"] >= self.retriever.cfg["retrieval"]["min_score"]
                    and (include_bibliography or (p.get("source_kind") != "bibliography" and not p.get("source_file", "").lower().endswith("-refs.pdf")))]
        if not relevant:
            return refusal(), passages
        if self.generator is None:
            self.generator = Generator(self.retriever.cfg["generation"])
        return self.generator.answer(question, relevant, self.stored), passages
