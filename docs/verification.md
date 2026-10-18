# Verification update — 18 October 2026

## Installed Desktop application

Python 3.11.9 and pinned dependencies are installed in `.venv311`. The default configuration supports local development; the strict 15-approved-book submission configuration remains separate. Local discovery does not imply coordinator approval. PDF metadata and sparse pages were reviewed; reviewed sparse-page exceptions are tied to each PDF hash.

The current collection contains **35 PDF files belonging to 5 distinct books**. Security Engineering chapter files count as one book. The keyword index has **9,867 excerpts**. The FAISS index contains **13,970 page-local passages**. Neither count establishes academic retrieval accuracy.

## Executed checks

- Full pytest suite: **67 passed**, with five third-party SWIG deprecation warnings.
- `python -m pip check`: no broken requirements.
- Both exact-revision pretrained models downloaded successfully and their completed weights matched published SHA-256 values: MiniLM (90,868,376 bytes) and Qwen2.5-0.5B-Instruct (988,097,824 bytes).
- Real MiniLM embeddings and FAISS built the complete 35-PDF index. A least-privilege query returned relevant passages from CS161, CyBOK, Computer Systems Security and Computer Security: The Foundations.
- Original CC0 demo fixture: real embedding retrieval returned the MFA page and hashing/encryption page for the corresponding questions.
- Real Qwen inference with keyword retrieval produced a paraphrased authentication/authorization comparison with a cited physical PDF page.
- A real least-privilege/MFA question combined notes from two distinct books, with numbered references, PDF filenames, physical pages and original passages. The actual Streamlit chat UI passed this test without application errors.
- A complex hashing/encryption/salting draft failed grounding and was refused. An unrelated liquid-nitrogen question was refused. Unsupported drafts were not exposed as answers.
- The final real Streamlit test used semantic retrieval and Qwen: a least-privilege/MFA explanation cited `security.pdf` page 84 and `ComputerSecurity-TheFoundations.pdf` page 44, representing two distinct books. It completed in about 55 seconds on this CPU. The local HTTP health endpoint returned 200.
- Automated tests cover added/changed/deleted books, cached extraction, source identity, invented citations, missing citations, numeric support, chapter grouping, submission separation and presentation of two-book explanations.

The default explanation mode uses a current semantic index and falls back to fresh keyword notes during automatic background vector preparation. The watcher checks every 20 seconds while the app is open; no recompilation is required.

## Quality limits and assignment work

The local 0.5B model has substantially less reasoning capacity than ChatGPT. Citation checks establish source provenance and reject some unsupported details; they do not prove semantic entailment or completeness. A small model may refuse a question whose answer exists in the books. Human review of actual answers remains necessary.

The 35-question draft evaluation dataset has not been independently annotated and scored. The 100% traceability / 80% Recall@5 / 80% human-correctness figures remain targets, not measured results. Complete coordinator approval, at least 15 distinct approved books, student/group details and the final reviewed evaluation before submission. No academic results were fabricated.

## Official-standards review

All 12 pages of the supplied version 1.0 standards were read. The audit and remaining gates are documented in `standards_audit.md`. The library was re-prepared successfully using the updated launcher. The preflight correctly reports 35 PDF entries, 5 distinct books, 0 coordinator-approved works and no reviewed final-test annotations. Original questions were assigned to validation; 40 new final-test candidates remain unreviewed and have not been used for tuning. The evaluator now records independent human rating fields, dataset fingerprints, split selection and resource measurements.

The first expanded test run encountered access denial in the system's existing pytest temporary directory. Re-running with a new workspace `--basetemp` resolved that environment issue. A discovery compatibility regression found by the tests was fixed. A fresh Torch import also stalled in optional device-backend discovery while scanning package metadata on OneDrive; the CPU configuration now disables that optional scan.

A subsequent check found missing package-root files and two launchers in the Desktop copy. The exact cause of those missing files is not established. Source files were restored from the prepared local export. A fresh Python 3.11 environment was installed from the cached pinned wheels under `Documents/Codex/runtimes/cybersecurity-chatbot-py311`, outside OneDrive. Launchers now prefer that environment. Restricted PDFs and model/index files remain in place and are excluded from GitHub.

## Clean-environment CI confirmation

The complete expanded suite passed on GitHub Actions Ubuntu/Python 3.11: **82 passed**, 5 third-party SWIG warnings, successful dependency installation and pip check. Run: https://github.com/liljuice734-hue/cybersecurity-transformer-chatbot/actions/runs/39156400919 (commit b7580045d1f58bf84e9f46ce140db52f8910ccd1). The earlier Windows development suite had 81 passing tests before the final evaluation-report test was added. These are software checks, not final academic benchmark scores. valuation/software_report.json records that distinction.
