import argparse
import json
import statistics
import time
from datetime import datetime, timezone
from .config import load_settings, resolve, write_json
from .retrieve import Retriever
from .generate import Assistant
from .citations import valid_response
from .benchmark import select_questions, dataset_fingerprint
from .resources import conditions, peak_process_ram_bytes


def recall_at_k(expected, retrieved):
    gold = {(s["book_id"], s["page"]) for s in expected}
    got = {(s["book_id"], s["page"]) for s in retrieved[:5]}
    return len(gold & got) / len(gold) if gold else None


def evaluate(cfg, questions, retrieval="semantic", split="test"):
    reviewed = select_questions(questions, split)
    environment = conditions(cfg)
    initialization_start = time.perf_counter()
    if retrieval == "keyword":
        from .offline import OfflineRetriever
        retriever = OfflineRetriever(cfg)
    elif retrieval == "semantic":
        retriever = Retriever(cfg)
    else:
        raise ValueError("retrieval must be keyword or semantic")
    assistant = Assistant(retriever)
    initialization_seconds = time.perf_counter() - initialization_start
    store = assistant.stored
    for q in reviewed:
        for s in q.get("relevant_sources", []):
            if not any(p["book_id"] == s["book_id"] and p["page"] == s["page"] for p in store.values()):
                raise ValueError(f'{q["id"]}: gold source is absent from the stored corpus')
    rows = []
    for q in reviewed:
        start = time.perf_counter()
        response, passages = assistant.ask(q["question"])
        elapsed = time.perf_counter() - start
        rows.append({"id": q["id"], "question": q["question"], "category": q.get("category"),
                     "split": split, "reference_answer": q["reference_answer"],
                     "relevant_sources": q.get("relevant_sources", []), "annotation_reviewer": q["reviewer"], "response": response,
                     "recall_at_5": recall_at_k(q.get("relevant_sources", []), passages) if q["answerable"] else None,
                     "format_valid": valid_response(response, store),
                     "citations_valid": all(s["chunk_id"] in store and all(store[s["chunk_id"]][k] == s[k] for k in s)
                                            for s in response["sources"]),
                     "source_count": len(response["sources"]),
                     "refusal_expected": not q["answerable"],
                     "latency_seconds": elapsed, "human_correct": None,
                     "reviewer": None, "reviewer_notes": "", "human_citation_support": None,
                     "human_groundedness": None, "peak_process_ram_bytes": peak_process_ram_bytes()})
    recalls = [r["recall_at_5"] for r in rows if r["recall_at_5"] is not None]
    unanswerable = [r for r in rows if r["refusal_expected"]]
    citations = sum(r["source_count"] for r in rows)
    return {"status": "measured_machine_checks_human_review_pending", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "settings": cfg, "retrieval_method": retrieval, "index": retriever.metadata,
            "dataset": {"sha256": dataset_fingerprint(questions), "split": split,
                        "reviewed_selected": len(reviewed), "unreviewed_selected": sum(q["split"] == split and q.get("reviewed") is not True for q in questions)},
            "conditions": environment, "retriever_initialization_seconds": initialization_seconds,
            "peak_process_ram_bytes": peak_process_ram_bytes(),
            "metrics": {"question_count": len(rows), "recall_at_5": statistics.mean(recalls) if recalls else None,
                        "format_valid_fraction": statistics.mean(r["format_valid"] for r in rows),
                        "citation_count": citations,
                        "citation_validity": sum(r["source_count"] for r in rows if r["citations_valid"]) / citations if citations else None,
                        "unanswerable_refusal_rate": statistics.mean(r["response"]["insufficient_evidence"] for r in unanswerable) if unanswerable else None,
                        "mean_latency_seconds": statistics.mean(r["latency_seconds"] for r in rows),
                        "max_latency_seconds": max(r["latency_seconds"] for r in rows),
                        "answerable_refusal_rate": statistics.mean(r["response"]["insufficient_evidence"] for r in rows if not r["refusal_expected"]) if any(not r["refusal_expected"] for r in rows) else None,
                        "human_answer_correctness": None, "human_citation_support": None, "human_groundedness": None},
            "latency_note": "First supported question includes cold generator loading; CPU wall-clock time.",
            "results": rows}


def summarize_human(report):
    rows = report["results"]
    ratings = [r["human_correct"] for r in rows if type(r.get("human_correct")) is bool]
    report["metrics"]["human_answer_correctness"] = sum(ratings) / len(ratings) if ratings else None
    report["metrics"]["human_reviewed_count"] = len(ratings)
    report["metrics"]["human_review_coverage"] = len(ratings) / len(rows) if rows else 0
    for field in ("human_citation_support", "human_groundedness"):
        completed = [r[field] for r in rows if type(r.get(field)) is bool]
        report["metrics"][field] = sum(completed) / len(completed) if completed else None
        report["metrics"][field + "_reviewed_count"] = len(completed)
    return report


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config")
    p.add_argument("--retrieval", choices=["keyword", "semantic"], default="semantic")
    p.add_argument("--split", choices=["train", "validation", "test"], default="test")
    p.add_argument("--questions", default="data/evaluation_questions.json")
    p.add_argument("--output", default="evaluation/runs/latest.json")
    p.add_argument("--summarize-human", help="Summarize an existing report after human ratings")
    a = p.parse_args()
    try:
        if a.summarize_human:
            report = summarize_human(json.loads(resolve(a.summarize_human).read_text(encoding="utf-8")))
        else:
            report = evaluate(load_settings(a.config), json.loads(resolve(a.questions).read_text(encoding="utf-8")), a.retrieval, a.split)
        write_json(resolve(a.output), report)
        print(json.dumps(report["metrics"], indent=2))
    except Exception as exc:
        p.exit(1, f"Evaluation failed: {exc}\n")


if __name__ == "__main__":
    main()
