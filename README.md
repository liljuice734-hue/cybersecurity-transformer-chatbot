# Cybersecurity Knowledge Assistant

Local textbook question answering with automatic library refresh, plain-language explanations and verifiable source locations.

**Assignment status:** runnable development baseline; final academic submission is pending. The current library has 5 distinct books in 35 PDFs, below the requirement for 15 approved books. See `docs/standards_audit.md` for the full standards review and remaining gates.

| Team detail | Status |
|---|---|
| Subject | Cybersecurity |
| Group name | No name assigned; students are paired in twos |
| Official group ID | Pending coordinator assignment; development uses LOCAL_TESTING |
| Student names and actual contributions | Pending; record in `config/team.json` |
| Planned roles | Student 1: corpus/retrieval; Student 2: generation/UI/evaluation; both cross-review sources and answers |

## Start the app

Double-click **Start Chatbot.cmd** in this folder. The launcher prefers the repaired Python 3.11 environment outside OneDrive, then falls back to a project virtual environment, prepares local book search and opens Streamlit.

```powershell
cd "$env:USERPROFILE\OneDrive\Desktop\cybersecurity-chatbot"
.\.venv311\Scripts\python.exe -u -m src.launch
```

There is no recompilation step. While the app is open, it checks `data/books` every **20 seconds**. Add, replace or remove PDFs there; the local index refreshes automatically. You can also click **Refresh library now**. Leave the app open while a newly copied PDF finishes indexing. Restarting the launcher also discovers changes.

Unchanged PDFs reuse cached extraction after their SHA-256 is checked. New or changed PDFs are extracted and indexed. Incomplete, corrupt or scanned files are reported; in local testing, readable books remain usable. Submission mode remains strict. Sparse-page review is tied to the exact PDF hash, so replacing a file invalidates its previous review. Existing conversation citations retain their saved evidence when the library refreshes.

## Answer styles

- **Explain & combine notes:** retrieves local notes, favors relevant evidence from different books, and asks a local instruction model to answer the question directly in plain language. The answer can paraphrase and synthesize sources. Numbered citations appear after each supported claim; expand **Source citations** for title, author, edition, PDF filename, physical page and the original passage.
- **Source excerpts:** shows original textbook text without a language model. Useful while the model is downloading and for inspecting primary evidence.
- **Semantic search + explanations:** uses Sentence Transformers and FAISS retrieval with the same explanation generator. This explicit mode requires a current semantic index; the UI reports when it is still being prepared.

The local keyword index syncs automatically. With the embedding model cached, the FAISS index also rebuilds automatically in the background. The default explanation style uses current semantic search when ready and fresh keyword search while vectors catch up. A vector rebuild can take several minutes on a CPU; new notes remain available through keyword search during that time. No PDFs or questions are sent to an inference API; model downloads fetch public pretrained files only.

## Enable rewritten answers

The explanation model has been downloaded and SHA-256 verified on this Desktop installation. For a fresh installation, double-click **Enable Explanations.cmd**. The public Qwen model download is about 1 GB. Downloads are resumable and the complete weights must match their published SHA-256 before installation. The sidebar shows locally cached download bytes. Once the model is complete, the app enables it on the next refresh/question.

```powershell
.\.venv311\Scripts\python.exe -u scripts\model_download.py --generation-only
```

The generator is [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) at exact commit `7ae557604adf67be50417f59c2c2f167def9a775`, with an Apache-2.0 model license. It is a small local instruction model, not the ChatGPT service. Its quality and speed depend on the hardware and evidence; do not assume ChatGPT-level reasoning. The application uses deterministic CPU PyTorch inference, a bounded context, and no paid APIs or scratch training.

For semantic retrieval as well, run **Download Transformer Models.cmd**, or:

```powershell
.\.venv311\Scripts\python.exe -u scripts\model_download.py
.\.venv311\Scripts\python.exe -u -m src.launch --transformer
```

The embedding model remains `sentence-transformers/all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. Complete exact-commit model snapshots load locally on later runs. Coordinator-approved models and revisions take priority; update the configuration and rebuild the semantic index as appropriate.

## Citation behavior

The model writes a direct explanation from supplied notes. When it supplies source tags, the application checks that those tags point to actual supplied notes and stored passages. If it omits tags, a conservative weighted vocabulary match attributes the paragraph to relevant supplied notes; weak matches are refused. The application supplies the original evidence and citation numbering, so the small model does not have to recopy quotations or format a bibliography. A failed draft gets one grounded revision; a separate source-selection pass can check a short revised answer. Only IDs from the actual supplied notes are accepted, and the original text and numerical checks still apply. Unknown source IDs and numerical details absent from the cited notes are rejected.

This checks source and evidence provenance, not semantic entailment. It **does not mathematically prove** that a paraphrase follows from its quotation or fully answers the question. Human correctness review is still required. A failed generation/verification returns an honest inability to verify an explanation, rather than pretending the textbook lacks the topic. When notes disagree, the prompt asks the model to explain the disagreement with separate citations.

## Library counts and metadata

The sidebar shows **distinct books** separately from **indexed PDF files**. Chapters of the same book share a work ID and count as one book. Each chapter file retains its own book ID and physical page numbering so citations point to the exact PDF you supplied.

The current local manifest is `data/book_manifest.local.json`. Unknown metadata is labelled for verification. Local discovery does not imply coordinator approval or redistribution permission. The original 15-entry approved-book template remains `data/book_manifest.json`, and strict submission settings remain `config/submission.yaml`.

For the final assignment, obtain **at least 15 distinct approved books**, complete the official group ID and metadata and use the approved configuration. The current collection must not be counted as 35 different books just because it contains many chapter PDFs.

## Fresh Windows setup

Use 64-bit Python 3.11. The Desktop launchers now prefer `%USERPROFILE%\Documents\Codex\runtimes\cybersecurity-chatbot-py311`, outside OneDrive. A project-local `.venv311` remains supported; these commands create that fallback environment:

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install --upgrade pip
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt
.\.venv311\Scripts\python.exe -m pip check
.\.venv311\Scripts\python.exe -m pytest -q
```

Select `.venv311\Scripts\python.exe` in VS Code. Direct package versions are pinned; `requirements-resolved.txt` records the verified installed environment. Source PDFs, extracted passages, models, virtual environments and evaluation runs stay out of public Git.

To validate with a generated original CC0 fixture rather than textbooks:

```powershell
.\.venv311\Scripts\python.exe -m src.demo
.\.venv311\Scripts\python.exe -m src.index --config config/demo.yaml
```

The demo does not count toward the approved corpus. For scanned PDFs, run an approved OCR tool and inspect the results before indexing. Physical PDF pages are one-based and may differ from printed page labels.

## Integration interface

```python
from src.retrieve import retrieve
passages = retrieve("What is least privilege?", top_k=5)
```

This standardized function continues to use the configured FAISS index. It returns passage text, score, book ID, title, page and chunk ID, with group/subject metadata. The keyword retriever offers the same method signature through `OfflineRetriever`.

`Assistant.ask(question)` returns a response and the retrieved candidates. The public response schema remains:

```json
{"answer":"A question-focused explanation with numbered citations","sources":[{"book_id":"a stored ID","page":1,"chunk_id":"a stored chunk ID"}],"insufficient_evidence":false}
```

The example IDs are placeholders, not real citations. Raw retrieval scores are not accuracy probabilities. Notes from a larger candidate pool can inform an explanation, while Recall@5 still measures the first five ranked results.

## Evaluation and submission

The dataset contains 35 validation drafts and 40 unreviewed final-test candidates. Annotate actual source pages and reference answers against the approved books and cross-check with the second student. The evaluator requires an explicit split, reviewer, reference answer, answerability and gold sources, rejects obvious cross-split duplicates, and records a dataset hash. None of these candidates establishes a final score. See `docs/dataset_card.md`.

```powershell
# Full assignment pipeline:
.\.venv311\Scripts\python.exe -m src.evaluate --split test --retrieval semantic --config config/submission.yaml --output evaluation/runs/semantic.json
# Current keyword retrieval plus the same explanation model:
.\.venv311\Scripts\python.exe -m src.evaluate --split validation --retrieval keyword --output evaluation/runs/keyword.json
```

Reports explicitly name the retrieval method. Do not label keyword retrieval as Transformer/FAISS performance. The evaluator measures page-level Recall@5, citation validity, format, refusals and latency. A human must rate each actual generated answer for correctness and completeness. Summarize completed ratings with `--summarize-human` as described in `docs/evaluation.md`.

Targets remain 100% citation traceability, 80% Recall@5 and 80% human correctness; these are **not measured results**. See `docs/verification.md` for checks actually executed. Student names, official group ID, university details, coordinator approvals and the final academic evaluation still need completion.

Further documentation: `docs/architecture.md`, `docs/answer_design.md`, `docs/transformer_explanation.md`, `docs/project_report.md`, `docs/demo_script.md` and `docs/submission_checklist.md`.

## Assignment checks and minimum run configuration

Use 64-bit Python 3.11 on Windows or Linux and a multi-core CPU. The assignment's 8 GB RAM / 10–20 GB free-disk figures are planning guidance; 16 GB RAM is preferable, and actual peak process RAM is measured by the evaluator. CPU generation can take tens of seconds. Model weights total about 1.08 GB on disk and need additional RAM and cache/index storage. Optional third-party hardware-backend auto-discovery is disabled for this CPU baseline to avoid slow package scans on OneDrive; set `TORCH_DEVICE_BACKEND_AUTOLOAD=1` explicitly only if testing a required external device backend.

Run `python -m src.preflight` for an honest readiness report. It currently exits nonzero because the approved corpus, official pair ID/details, reviewed held-out dataset and final human assessment are incomplete. A group name is not required. Record actual student contributions in `config/team.json`; do not invent approvals or evaluation scores. GitHub Actions runs the automated acceptance suite without downloading models or books.

The supplied standards were reviewed in full. See `docs/standards_audit.md` for the requirement-by-requirement mapping and `docs/dataset_card.md` for the split/review protocol. Fine-tuning and merging remain optional experiments; no adapters have been trained or merged.

To reproduce the preferred Windows runtime outside OneDrive:

```powershell
$runtimePath = Join-Path $env:USERPROFILE 'Documents\Codex\runtimes\cybersecurity-chatbot-py311'
py -3.11 -m venv $runtimePath
& "$runtimePath\Scripts\python.exe" -m pip install -r requirements.txt
& "$runtimePath\Scripts\python.exe" -m pip check
& "$runtimePath\Scripts\python.exe" -m pytest -q
```

Run those commands from the project folder. The launchers discover that location automatically. Virtual environments contain many generated files and should stay outside cloud-synced folders; keep your project and permitted books on Desktop if desired. The repaired local runtime was installed from cached pinned wheels.
