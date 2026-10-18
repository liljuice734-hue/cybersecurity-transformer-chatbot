# Assignment standards audit — 18 October 2026

Compared with the supplied **130-Group Collaborative Transformer Chatbot Project, Official Assignment Standards & Implementation Requirements, version 1.0**, all 12 pages. This is an implementation review, not coordinator acceptance.

| Standard and PDF pages | Current evidence | Remaining action |
|---|---|---|
| Book-grounded RAG, pp. 2, 4–5 | Real PDF extraction, page-local chunks, pinned MiniLM embeddings, FAISS, Qwen generation, source verification and refusal | Coordinator must confirm the shared approved embedding ID/revision; generation configuration is pinned and recorded |
| At least 15 books, pp. 2–3, 11 | 35 local PDF files, **5 distinct works**; chapter PDFs grouped by work ID | Add at least 10 more distinct suitable books and obtain approval; the blank 15-record template is not a corpus |
| Bibliography, permissions, processing status, pp. 2–3 | Local manifest preserves verified title/author/edition, identifiers, permission basis, source type and processing fields; diagnostics retain hashes and sparse-page issues | Verify missing publisher/year/URL information where available; inspect equations, tables and figures as well as sparse pages; local access is not approval or redistribution permission |
| Common passage/retrieval/response interfaces, pp. 4–5 | `retrieve(question: str, top_k: int = 5) -> list`; required metadata travels with passages; answer/sources/insufficient_evidence schema tested | Use official group ID before integration; current LOCAL_TESTING ID is development only |
| Evidence-backed synthesis and abstention, pp. 2, 4–6, 11 | Plain-language paraphrases, multi-book selection, original-source expansion, ID/page/text checks and conservative refusals; real two-book inference verified | Small local model can misinterpret evidence; provenance checks do not establish semantic support. Independent reviewers must rate correctness, citation support and groundedness |
| Dataset separation and leakage control, pp. 6–7 | 35 existing questions explicitly validation; 40 new unreviewed final-test candidates; evaluator selects one split, rejects missing annotations and obvious cross-split duplicates, fingerprints the dataset | Two students must review references/pages against the complete approved corpus, freeze the final test and avoid tuning after its first run. Similarity checks cannot prove absence of all leakage |
| Actual evaluation results, pp. 6–7, 10–11 | Automated software tests and development smoke checks recorded separately; evaluation report supports recall, citation traceability, answerable refusals, unanswerable refusals, correctness and human coverage | Final benchmark is **not run**. All 40 test candidates are unreviewed; 80% targets have not been established |
| Laptop efficiency, pp. 6, 9 | Evaluator records OS/Python/CPU, cached model sizes, index storage, free disk, process peak RAM, retrieval initialization and answer latency | Run the full reviewed benchmark on the target student laptops; process peak RAM excludes children and is not total system RAM |
| Cross-group integration, pp. 8, 10 | Common retrieval API and reproducible build instructions; exact embedding revision recorded; restricted text/index stays local | Coordinator integration team supplies router/shared acceptance requirements; no claim of integrating 130 groups |
| Optional fine-tuning and merging, pp. 2, 8, 10 | Baseline is pretrained RAG; experiment plan retained under `experiments/lora` | Fine-tuning is optional. No adapters trained or merged. Do not upload duplicate pretrained weights or claim a merge improved results |
| README, team, environment, pp. 9–10 | Python 3.11 environment, pinned direct and resolved dependencies, launchers, two-person role plan, known limitations, tests and CI workflow | Student names and actual contributions pending. User reports no group name; official ID can be assigned separately |
| Submission package and safe sharing, pp. 10–12 | Source, configuration, manifest template, dataset, evaluation tooling, demo instructions, `python -m src.preflight`; Git excludes PDFs, extracted passages, indexes, caches, credentials and weights | GitHub upload contains code and templates. Permitted source books must be obtained separately to reproduce the real corpus |

## Completion decision

**The software is runnable, but the assignment is not yet complete.** The hard remaining gates are approved corpus size, coordinator-approved configuration, official pair/student details, independently reviewed test annotations, an actual held-out report and human assessment. A passing unit-test suite is not a substitute for these gates. `src.preflight` reports pending gates and returns a nonzero exit status until they are satisfied.

## Changes made during this review

- Added enforced split selection, annotation validation, duplicate-question detection and dataset fingerprints.
- Kept existing questions on the validation side; added 40 diverse, unreviewed final-test candidates covering factual, reasoning, cross-book, technical, absent-answer and citation-checking tasks. Candidate questions are not gold data.
- Added separate human ratings for answer correctness, citation support and groundedness, with denominators; no ratings auto-filled from machine checks.
- Added portable efficiency measurement, manifest completeness checks, pair metadata and an honest submission preflight.
- Added GitHub Actions acceptance tests and expanded exclusion rules for local data/weights/credentials.
- Updated documentation to distinguish actual local checks, recommended targets and outstanding academic work.

## Reproduce the checks

```powershell
.\.venv311\Scripts\python.exe -m pip check
.\.venv311\Scripts\python.exe -m pytest -q
.\.venv311\Scripts\python.exe -m src.preflight
# Expected now: nonzero exit with pending academic requirements.

# Only after independent review and freezing the final dataset/configuration:
.\.venv311\Scripts\python.exe -m src.evaluate --config config/submission.yaml --split test --retrieval semantic --output evaluation/runs/final.json
# Fill reviewer, human_correct, human_citation_support, human_groundedness and notes in each result.
.\.venv311\Scripts\python.exe -m src.evaluate --summarize-human evaluation/runs/final.json --output evaluation/runs/final-reviewed.json
.\.venv311\Scripts\python.exe -m src.preflight --config config/submission.yaml --report evaluation/runs/final-reviewed.json
```
