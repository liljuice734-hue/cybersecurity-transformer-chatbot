# System architecture

```mermaid
flowchart TD
  A[Local PDF folder and manifest] --> B[Discovery and metadata validation]
  B --> C[Page extraction, cleaning and OCR diagnostics]
  C --> D[Page-local chunks and preserved source metadata]
  D --> K[Automatically synced SQLite keyword index]
  D --> E[Sentence Transformer embeddings]
  E --> F[Background-synced FAISS semantic index]
  Q[User question] --> R[Relevant candidate retrieval]
  K --> R
  F --> R
  R --> N[Focused notes from relevant distinct books]
  N --> G[Local instruction Transformer]
  G --> V[Source attribution and stored-evidence verification]
  V --> O[Plain-language answer with numbered citations]
  V --> X[Honest inability to verify an answer]
  O --> U[Streamlit chat and original-source expander]
```

Book discovery uses PDF metadata and preserves existing verified manifest records. A distinct work ID groups chapter files belonging to one book. Every file retains a unique book ID, physical PDF pages and chunk IDs. Unknown metadata stays explicitly unverified; local testing does not imply coordinator approval.

The automatic keyword index is updated only after successful extraction. Reusing cached passages requires an identical PDF SHA-256. Metadata changes propagate even when text is reused. The separate FAISS path normalizes MiniLM vectors and uses exact inner-product search, equivalent to cosine similarity. Its immutable generations are published through a CURRENT pointer and checked for corruption/configuration mismatch. When the cached embedding model is available, the library watcher schedules background semantic rebuilds after source changes. The default explanation style uses current semantic search and falls back to newly refreshed keyword notes while the rebuild completes. A process lock serializes semantic builds.

Both retrieval modes can use the same explanation generator. Candidate selection favors complementary relevant notes from different works, rather than counting chapters as separate books. A bounded prompt supplies focused original spans with temporary source labels. A decoder-only Qwen instruction model returns a direct paraphrased explanation with source tags where possible. If the model omits tags, conservative matching to the supplied notes can add them; weak matches are refused.

The application verifies source identity, page/chunk metadata and supplied-note membership in stored original text. It then builds citation numbers from stored sources. Prose is no longer required to be copied verbatim. Provenance checks are separate from semantic correctness and require human evaluation. Invalid drafts produce an honest refusal, not an unchecked paraphrase.

There is no scratch training or required LoRA. The index/configuration records model identifiers and exact revisions. A coordinator can integrate the standardized retrieval interface without merging incompatible model weights. Keyword and semantic evaluation results must remain clearly labelled.
