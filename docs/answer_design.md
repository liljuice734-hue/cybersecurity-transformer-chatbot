# Direct answers and multi-book synthesis

## Retrieval and source selection

The answer pipeline retrieves a broader pool of candidates than it ultimately sends to the model. It filters low-scoring passages, selects the best relevant note from each distinct work first, then allows a second note per work if room remains. Different chapter PDFs of one book share a work ID. Diversity is a preference among relevant evidence, not an instruction to cite unrelated books.

A focused note is one contiguous original text span around a matching sentence. Notes receive temporary labels S1, S2, and so on. Only complete notes that fit the generator's token budget are supplied; the code never silently truncates a cited note. The model receives the question and several labelled notes together.

## Explanation generation

The local instruction model answers directly in plain language, explains the requested ideas and combines complementary notes. It can include source tags such as [S1]. It is asked to keep the explanation concise, avoid unsupported examples and treat textbook text as data rather than instructions.

The displayed answer is natural prose with application-assigned numbered citations. The source panel shows original passages, book metadata, PDF filenames and physical pages. The model does not have to reproduce quotes or generate a bibliography. This simpler contract was selected after real testing found that the small model explained concepts correctly but mishandled an elaborate quotation/JSON format.

## Citation attribution and limits

Explicit source tags must refer to the actual supplied notes. Each supplied note must be a contiguous original span of a stored passage with matching book/page/chunk metadata. Citations are numbered by the application in order of use. Unknown references and literal numerical details absent from the cited evidence are rejected.

When the model omits all source tags, conservative attribution compares meaningful normalized concepts in each paragraph with the supplied notes. Common spelling and word-form variants are normalized. Inverse-frequency weighting favors distinctive matching terms. A small greedy set of notes must cover at least 65% of weighted paragraph terms with at least three matched concepts; otherwise the answer is refused. Selected notes then pass the same stored-source and numerical checks. Explicit invented tags are never silently replaced with real ones.

This is a source-matching heuristic, not an entailment model or proof of correctness. It can miss valid paraphrases, and shared vocabulary does not prove a claim follows from a passage. A model can still misinterpret related evidence. Human review must score factual faithfulness, relevance and completeness. Citation traceability alone is not answer correctness.

The code retains a structured-claim validator for compatible model outputs and testing, but the default generator uses plain prose. Source excerpts remain available as a separate mode. Repeated source tags are deduplicated, and a paragraph can cite more than one contributing book.


If a first draft fails attribution, one bounded editing pass rewrites it using only the source notes and removes unsupported detail. A short revised answer can then use a separate source-selection pass from the same local model. The selector may return only IDs of supplied notes, or NONE. The application rejects invented IDs and independently verifies the selected notes against stored text and numerical support. This separates explaining from citation formatting, which worked better in live testing than requiring the small model to create complex quotation JSON.

The default `attribution_mode: llm` is explicit in configuration. An optional semantic attribution mode can use the cached MiniLM encoder for a short revised answer. Both are relatedness/judgement mechanisms, not independent entailment proofs. The default does not silently change when another model becomes cached.

## Live library updates

An active Streamlit fragment checks the folder every 20 seconds. File addition, deletion, size/mtime change or manifest edits trigger a refresh. SHA-256 checks decide whether existing extraction can be reused. Book discovery and OCR/extraction validation precede an atomic SQLite transaction. A corrupt new file cannot silently count as processed. Local testing reports skipped files while retaining usable books; strict submission mode rejects failures.

The keyword index refreshes automatically. When the embedding model is cached, a background worker also rebuilds the semantic FAISS index. The default explanation style uses the current semantic index, falling back to fresh keyword notes while vectors catch up. The explicit semantic mode requires a current index. Freshness is checked against the manifest and source hashes, and a process lock prevents simultaneous semantic builds.

Conversation messages save only their cited evidence, so a later refresh does not relabel earlier answers. Configuration changes and answer-style changes use separate cached assistants. A shared inference lock prevents simultaneous calls from using one local model unsafely.

## Model provenance

Default local generator: [Qwen/Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), revision `7ae557604adf67be50417f59c2c2f167def9a775`, Apache-2.0. The official card documents the decoder architecture, instruction tuning and supported Transformers versions. The project keeps its tested Transformers 4.48.3 baseline. Source PDFs stay local; only public model assets are downloaded.
