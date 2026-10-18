"""Validate annotations before evaluating a single, explicitly selected split."""
import hashlib
import json
import re

SPLITS = {"train", "validation", "test"}


def tokens(question):
    return set(re.findall(r"[a-z0-9]+", question.casefold()))


def select_questions(questions, split="test"):
    if split not in SPLITS:
        raise ValueError("Select train, validation or test explicitly")
    seen = set()
    for q in questions:
        if not isinstance(q.get("id"), str) or q["id"] in seen:
            raise ValueError("Question IDs must be present and unique")
        seen.add(q["id"])
        if q.get("split") not in SPLITS:
            raise ValueError(f'{q["id"]}: record an explicit train/validation/test split')
        if not isinstance(q.get("question"), str) or not tokens(q["question"]):
            raise ValueError(f'{q["id"]}: question is empty')
    for i, left in enumerate(questions):
        for right in questions[i + 1:]:
            if left["split"] == right["split"]:
                continue
            a, b = tokens(left["question"]), tokens(right["question"])
            if len(a & b) / len(a | b) >= 0.85:
                raise ValueError(f'Possible cross-split leakage: {left["id"]} and {right["id"]}')
    selected = [q for q in questions if q["split"] == split and q.get("reviewed") is True]
    if not selected:
        raise ValueError(f"No reviewed questions in {split}; complete independent source/reference review first")
    for q in selected:
        if not isinstance(q.get("reviewer"), str) or not q["reviewer"].strip():
            raise ValueError(f'{q["id"]}: record the annotation reviewer')
        if type(q.get("answerable")) is not bool:
            raise ValueError(f'{q["id"]}: set answerable to true or false')
        if not isinstance(q.get("reference_answer"), str) or not q["reference_answer"].strip():
            raise ValueError(f'{q["id"]}: record a reviewed reference answer or refusal rationale')
        sources = q.get("relevant_sources", [])
        if not isinstance(sources, list) or (q["answerable"] and not sources):
            raise ValueError(f'{q["id"]}: answerable questions require gold book/page sources')
        if not q["answerable"] and sources:
            raise ValueError(f'{q["id"]}: unanswerable questions must not have gold sources')
        for source in sources:
            if not isinstance(source.get("book_id"), str) or type(source.get("page")) is not int or source["page"] < 1:
                raise ValueError(f'{q["id"]}: gold sources need a book ID and positive physical page')
    return selected


def dataset_fingerprint(questions):
    return hashlib.sha256(json.dumps(questions, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
