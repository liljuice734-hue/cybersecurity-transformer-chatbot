# Cybersecurity Knowledge Assistant

Local textbook question answering with automatic library refresh, plain-language explanations and verifiable source locations.

**Offline-first • FAISS + Keyword dual retrieval • Local Qwen2.5-0.5B • No API keys • Citation-checked**

## License
MIT

## Features

- **Automatic library refresh:** Checks `data/books` every 20 seconds. Add, replace or remove PDFs; index updates automatically. Click **Refresh library now** or restart the launcher.
- **Dual retrieval:** Local keyword index (always ready) + Semantic search with Sentence Transformers and FAISS (rebuilds in background).
- **Local generation:** [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) at commit `7ae557604adf67be50417f59c2c2f167def9a775` (Apache-2.0). Deterministic CPU PyTorch inference, bounded context, no paid APIs.
- **Citation provenance:** Model output is checked against supplied passages. Unknown source IDs and numbers absent from cited notes are rejected. Source panel shows title, author, edition, PDF filename, physical page and original passage.
- **Efficient caching:** Unchanged PDFs reuse cached extraction after SHA-256 check. Sparse-page review tied to exact PDF hash.
- **Evaluation harness:** Page-level Recall@5, citation validity, format, refusals and latency.

## Start the app

Double-click **Start Chatbot.cmd** in this folder. The launcher prepares local book search and opens Streamlit.

```powershell
cd .\cybersecurity-chatbot
.\.venv311\Scripts\python.exe -u -m src.launch
```

There is no recompilation step. Leave the app open while a newly copied PDF finishes indexing.

## Answer styles

- **Explain & combine notes:** Retrieves local notes, favors relevant evidence from different books, and asks a local instruction model to answer in plain language with numbered citations.
- **Source excerpts:** Shows original textbook text without a language model. Useful while the model is downloading.
- **Semantic search + explanations:** Uses FAISS retrieval with the same explanation generator. Requires current semantic index; UI reports when still preparing.

No PDFs or questions are sent to an inference API; model downloads fetch public pretrained files only.

## Enable rewritten answers

The explanation model download is about 1 GB, resumable and SHA-256 verified before installation.

Double-click **Enable Explanations.cmd** or run:

```powershell
.\.venv311\Scripts\python.exe -u scripts\model_download.py --generation-only
```

For semantic retrieval as well, run **Download Transformer Models.cmd**, or:

```powershell
.\.venv311\Scripts\python.exe -u scripts\model_download.py
.\.venv311\Scripts\python.exe -u -m src.launch --transformer
```

- Generator: `Qwen2.5-0.5B-Instruct` at `7ae557604adf67be50417f59c2c2f167def9a775`
- Embedding: `sentence-transformers/all-MiniLM-L6-v2` at `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`

Exact-commit snapshots load locally on later runs.

## Citation behavior

- Model writes direct explanation from supplied notes
- App checks that source tags point to actual supplied notes and stored passages
- If tags omitted, conservative weighted vocabulary match attributes paragraph; weak matches are refused
- Original evidence and citation numbering supplied by app, not model
- Failed draft gets one grounded revision
- Checks provenance, not semantic entailment — human correctness review still required
- Failed verification returns honest inability to verify, not "textbook lacks topic"

## Library counts and metadata

Sidebar shows **distinct books** separately from **indexed PDF files**. Chapters of same book share work ID and count as one book. Each chapter file retains own book ID and physical page numbering.

- Current local manifest: `data/book_manifest.local.json`
- Template: `data/book_manifest.json` (15-entry example)
- Bring your own PDFs — do not commit copyrighted books. Demo uses CC0 fixtures.

## Fresh Windows setup

Use 64-bit Python 3.11, multi-core CPU, 16 GB RAM recommended, 10-20 GB free disk. Model weights ~1.08 GB plus cache/index.

```powershell
py -3.11 -m venv .venv311
.\.venv311\Scripts\python.exe -m pip install --upgrade pip
.\.venv311\Scripts\python.exe -m pip install -r requirements.txt
.\.venv311\Scripts\python.exe -m pip check
.\.venv311\Scripts\python.exe -m pytest -q
```

Select `.venv311\Scripts\python.exe` in VS Code. Pinned versions in `requirements.txt`; verified environment in `requirements-resolved.txt`. Keep models, venvs, PDFs and evaluation runs out of Git.

To validate with CC0 fixture:

```powershell
.\.venv311\Scripts\python.exe -m src.demo
.\.venv311\Scripts\python.exe -m src.index --config config/demo.yaml
```

For scanned PDFs, run approved OCR and inspect before indexing. Physical PDF pages are one-based.

## Integration interface

```python
from src.retrieve import retrieve
passages = retrieve("What is least privilege?", top_k=5)
```

Returns passage text, score, book ID, title, page and chunk ID with group/subject metadata. `OfflineRetriever` offers same signature.

`Assistant.ask(question)` returns:

```json
{"answer":"Explanation with numbered citations","sources":[{"book_id":"stored ID","page":1,"chunk_id":"stored chunk ID"}],"insufficient_evidence":false}
```

Raw retrieval scores are not accuracy probabilities.

## Evaluation

Dataset contains validation drafts and final-test candidates. Annotate actual source pages and reference answers against approved books.

```powershell
# Full pipeline (semantic):
.\.venv311\Scripts\python.exe -m src.evaluate --split test --retrieval semantic --config config/submission.yaml --output evaluation/runs/semantic.json

# Keyword + same explanation model:
.\.venv311\Scripts\python.exe -m src.evaluate --split validation --retrieval keyword --output evaluation/runs/keyword.json
```

Reports name retrieval method. Do not label keyword as Transformer/FAISS. Evaluator measures Recall@5, citation validity, format, refusals and latency. Human must rate correctness/completeness. Summarize with `--summarize-human`.

Targets: 100% citation traceability, 80% Recall@5, 80% human correctness — these are targets, not measured results. See `docs/verification.md`.

Further docs: `docs/architecture.md`, `docs/answer_design.md`, `docs/transformer_explanation.md`, `docs/project_report.md`, `docs/demo_script.md`, `docs/submission_checklist.md`, `docs/standards_audit.md`, `docs/dataset_card.md`.

## Preflight check

```powershell
.\.venv311\Scripts\python.exe -m src.preflight
```

Checks readiness (books, models, indexes). See `docs/standards_audit.md` for requirement mapping.

## Reproducible runtime outside synced folders

```powershell
$runtimePath = Join-Path $env:USERPROFILE 'Documents\Codex\runtimes\cybersecurity-chatbot-py311'
py -3.11 -m venv $runtimePath
& "$runtimePath\Scripts\python.exe" -m pip install -r requirements.txt
& "$runtimePath\Scripts\python.exe" -m pip check
& "$runtimePath\Scripts\python.exe" -m pytest -q
```

Launchers discover that location automatically. Keep venvs outside OneDrive/cloud sync.

## Demo mode

```powershell
.\.venv311\Scripts\python.exe -m src.demo
```

Generates original CC0 fixture, does not count toward corpus.
