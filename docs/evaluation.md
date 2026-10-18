# Evaluation protocol

No approved-corpus scores are available until approved PDFs and reviewed annotations are supplied. `evaluation/report.json` deliberately stores null results. Demonstration results, if run, must stay labelled as synthetic-fixture checks.

The current draft has 35 validation questions and 40 test candidates across six categories; all require independent review. Use approximately 30–50 reviewed final questions across the approved corpus. Each student drafts questions from specific approved pages; the other verifies answerability, reference answer and gold pages. Include realistic questions needing comparison or reasoning and questions absent from the corpus. Do not mark a question unanswerable simply because the first retrieval run failed. Keep final test questions separate from development questions used to tune the minimum cosine score or chunk sizes.

For every reviewed answerable question, compute `|gold pages ∩ top-5 pages| / |gold pages|`. Average these values for Recall@5. This is page-level recall, not hit-rate and not answer accuracy. Multiple chunks from one page count once. A document-wide gold reference without pages is not sufficient. Unanswerable questions are excluded from recall because they have no relevant source set.

Citation validity checks that emitted source identifiers match stored passages. The explanation pipeline checks cited note membership in stored source text and verifies each book/page/chunk identifier. Conservative source matching is used when tags are omitted; this is not semantic entailment verification. A valid citation does not prove that the answer is relevant, comprehensive or correct. Track citation count, refusal rates and human correctness alongside validity; zero emitted citations produce null citation validity.

Human correctness: a reviewer assigns true only if the generated answer addresses the question correctly and sufficiently, with supporting evidence. Unsupported claims, irrelevant quotes and answerable-question refusals receive false. For deliberately unanswerable questions, an appropriate refusal receives true. Record reviewer identity and notes. If reviewers disagree, resolve using the actual book passage, preserving notes. Human correctness is the mean of completed ratings; full review coverage is necessary for the final target comparison.

The evaluator records schema validity, source count, unanswerable-refusal rate and per-question latency. The first supported request includes generator initialization, so its cost is visible. Index/model initialization before the query loop is excluded. Report CPU, RAM, OS, Python, resolved dependencies and whether models were already cached. Repeat warm performance measurements only when a defined experiment calls for them; do not invent a hardware benchmark.

Targets proposed in the request are 100% citation traceability, at least 80% Recall@5 and at least 80% human correctness. They are not results or guarantees. Report the exact denominator, corpus size and all failures, and explain any changes mandated by the official assignment PDF.

The evaluator accepts --retrieval keyword or --retrieval semantic and records the selected method. Compare results only under the same defined pipeline and dataset. The automatically synced keyword path with a generative Transformer must not be reported as FAISS embedding retrieval.

## Enforced split and resource reporting

The evaluator selects only the requested `--split` (default `test`), requires reviewer/reference annotations, rejects obvious cross-split question duplication and fingerprints the complete dataset. Missing or draft gold data fails before model loading. See `dataset_card.md`. These checks do not inspect future training corpora or establish absence of every near-duplicate.

Each result preserves the reference answer, gold pages, annotation reviewer and selected split for the human reviewer. Rate `human_correct`, `human_citation_support` and `human_groundedness` separately, record `reviewer` and notes, then summarize with `--summarize-human`. A source ID resolving to a real passage is traceability; a reviewer deciding that the passage supports the claim is citation correctness.

Efficiency fields record Python/OS/CPU, cached weight sizes, active semantic index bytes, free disk, retrieval initialization and peak process resident RAM. Peak RAM includes startup/model loading, excludes child processes and is not total system memory. The first generated response includes model initialization in its latency. Report hardware/runtime failures alongside successful measurements.
