"""Read-only submission audit against assignment standards v1.0 (pages 2–12)."""
import argparse
import json
from .config import load_settings, resolve, write_json
from .benchmark import select_questions, dataset_fingerprint


def audit_manifest(books):
    usable = [b for b in books if all(isinstance(b.get(k), str) and b[k].strip() for k in
              ("book_id", "title", "author", "edition", "path", "permission_basis"))]
    def identity(b):
        return b.get("work_id") or tuple(b[k].strip().casefold() for k in ("title", "author", "edition"))
    works = {identity(b) for b in usable}
    approved = {identity(b) for b in usable if b.get("approved") is True}
    missing = [{"book_id": b.get("book_id"), "fields": [k for k in
              ("subject", "source_type", "processing_status", "permission_status", "publisher", "year", "isbn") if k not in b]} for b in usable]
    return {"pdf_entries":len(books), "complete_core_entries":len(usable), "distinct_books":len(works),
            "distinct_approved_books":len(approved), "additional_metadata_missing":[m for m in missing if m["fields"]]}


def audit(cfg, questions, team, books, report=None):
    summary=audit_manifest(books)
    gates=[]
    def gate(name, passed, detail): gates.append({"requirement":name,"passed":bool(passed),"detail":detail})
    gate("At least 15 distinct approved books",summary["distinct_approved_books"] >= 15,summary)
    gate("Complete book metadata and processing/permission status",summary["complete_core_entries"] == len(books) and not summary["additional_metadata_missing"], "Unknown optional bibliography may be null; verify available details against the actual books")
    gate("Official group ID assigned",bool(team.get("group_id")) and team.get("group_id") == cfg["group_id"] and cfg["group_id"] not in {"LOCAL_TESTING","REPLACE_WITH_GROUP_ID"},"A two-person pair may use a coordinator-assigned ID without a group name")
    gate("Two team members and actual contributions recorded",len(team.get("members",[])) == 2 and all(m.get("name") and m.get("actual_contribution") for m in team.get("members",[])),"Names and contributions must be supplied by the students")
    gate("Project-approved embedding revision recorded",cfg.get("coordinator_approval",{}).get("embedding") is True,"The standard requires the shared approved embedding revision but does not nominate its ID. Local generation must record its exact model/revision; hosted services need separate approval")
    gate("Strict submission configuration",cfg.get("mode") == "submission" and cfg["minimum_books"] >= 15,"Development mode does not qualify as approved submission")
    try:
        reviewed_test=select_questions(questions,"test")
        annotations_ok=True
    except ValueError as exc:
        reviewed_test=[]
        annotations_ok=False
        annotation_error=str(exc)
    gate("Reviewed held-out test annotations",annotations_ok,{"reviewed_test_count":len(reviewed_test),"recommended_benchmark_range":"30–50 questions","error":None if annotations_ok else annotation_error})
    report=report or {}
    rows=report.get("results") or []
    settings=report.get("settings",{})
    measured=bool(rows) and report.get("dataset",{}).get("split") == "test" and report.get("dataset",{}).get("sha256") == dataset_fingerprint(questions)
    measured=measured and {r.get("id") for r in rows} == {q["id"] for q in reviewed_test}
    measured=measured and all(settings.get(k) == cfg.get(k) for k in ("group_id","embedding","generation","chunk_tokens","overlap_tokens"))
    measured=measured and all(type(r.get(k)) is bool for r in rows for k in ("human_correct","human_citation_support","human_groundedness")) and all(r.get("reviewer") for r in rows)
    gate("Actual held-out report and independent human ratings",measured,"Report must match the frozen dataset, selected test IDs and model/configuration; every answer needs reviewer ratings of correctness, citation support and groundedness. Unit tests cannot substitute for these ratings")
    return {"standard":"130-Group Collaborative Transformer Chatbot Project v1.0", "status":"ready_for_final_review" if all(g["passed"] for g in gates) else "not_submission_ready", "gates":gates,
            "note":"Passing checks cannot grant coordinator approval or certify human correctness; document approved exceptions explicitly"}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--config")
    p.add_argument("--output",default="evaluation/runs/submission_preflight.json")
    p.add_argument("--report",default="evaluation/report.json")
    a=p.parse_args()
    cfg=load_settings(a.config)
    def read(path): return json.loads(resolve(path).read_text(encoding="utf-8"))
    report=audit(cfg,read("data/evaluation_questions.json"),read("config/team.json"),read(cfg["manifest"]),read(a.report))
    write_json(resolve(a.output),report)
    print(json.dumps(report,indent=2))
    if report["status"] != "ready_for_final_review": raise SystemExit(1)


if __name__ == "__main__": main()
