# Cybersecurity Knowledge Assistant — A Transformer-Based RAG Chatbot

University: [complete]  
Course: Computer Architecture [code]  
Lecturer: [complete]  
Group: [complete]  
Student 1: [name and ID]  
Student 2: [name and ID]  
Submission deadline supplied: Monday, 19 October 2026  
Actual submission date: [complete]

## Abstract

This project implements a local retrieval-augmented question-answering assistant for cybersecurity textbooks. PyMuPDF extracts text from individual PDF pages. A pretrained Sentence Transformer embeds overlapping passages, and a FAISS index retrieves related evidence. A compact pretrained instruction model produces question-focused paraphrases using notes from relevant books. Each explanation cites supplied original evidence; source identity and stored-passage provenance are checked before display. A Streamlit interface presents answers and citations. Approved-corpus evaluation is pending because the approved textbooks and reviewed gold annotations were not supplied at implementation time. Results below must be completed from actual runs.

## Context and requirements

The supplied project brief describes a university collaboration of 130 groups, with two students in this group responsible for at least 15 approved cybersecurity books. The project requires reproducible models, standardized retrieval, citations and future subject integration. No official assignment PDF was present in the initial workspace. [Record subsequent coordinator requirements and changes here.]

## Design and implementation

The system separates ingestion, token-aware chunking, embeddings, index publication, retrieval, generation, verification and presentation. Required passage metadata is retained throughout the pipeline. Physical PDF page numbers are one-based; page labels are preserved separately. Sparse pages are reported rather than silently considered successful. Failed ingestion prevents index replacement.

The selected embedding model is all-MiniLM-L6-v2 and the current explanation generator is Qwen2.5-0.5B-Instruct, both at exact commits recorded in configuration. The automatically refreshed keyword path and the separate semantic/FAISS path are labelled separately. These choices prioritize local CPU use and a modest model footprint. They are general-purpose models with short contexts and limited domain reasoning; coordinator approval remains necessary. No scratch training or fine-tuning is performed.

The generation strategy permits paraphrasing and synthesis across relevant distinct books. The model produces plain-language explanations. The application checks source tags, or uses conservative matching to supplied notes when tags are omitted, then validates stored book/page/chunk provenance and numbers the citations. A failed draft can receive one grounded revision and a separate source-selection pass, with unknown sources still rejected. These checks reduce fabricated references but do not prove semantic entailment. Human correctness review remains essential. The interface also retains an explicit original-excerpt mode.

## Computer Architecture relevance

The application uses matrix multiplication in attention and embedding inference, CPU memory for weights and activations, and vector storage/search. Short contexts reduce attention cost. Exact FAISS search scales linearly with the number of stored vectors. [Add measured hardware information and latency; do not substitute estimates for measurements.]

## Data and permissions

Approved books: [complete verified table with title, author, edition, identifier, approval and permission basis].  
Number successfully processed: [actual]  
Pages requiring OCR or review: [actual]  
Total passages: [actual]  
PDF page mapping checks: [record examples]

The submission manifest contains 15 completion records rather than invented bibliography. Local testing currently groups chapter PDFs under their parent work; file count must not be presented as distinct-book count. The demonstration fixture is original generated text and is not counted as a textbook. PDFs and extracted textbook text are excluded from public version control by default.

## Evaluation methodology and results

Annotate approximately 30–50 questions with verified book/page sources and reference answers. Include factual, reasoning, comparison, technical and absent-from-corpus questions. Measure page-level Recall@5, citation validity, schema validity, refusals and latency. Human review evaluates the actual generated answer rather than assuming correctness from citation validity.

| Measure | Proposed target | Actual result |
|---|---|---|
| Citation traceability | 100% | Pending approved-corpus run |
| Recall@5 | At least 80% | Pending |
| Human answer correctness | At least 80% | Pending |
| Reviewed questions | Approximately 30–50 | Pending |
| Human review coverage | 100% | Pending |
| Mean and maximum latency | Measure locally | Pending |

Attach the final configuration, resolved dependency list, hardware, dataset annotations and machine report. Report every missed target honestly. Software checks actually executed are recorded separately in `verification.md` and do not replace evaluation on textbooks.

## Limitations and future work

PDF layout and OCR quality can affect retrieval. The low-text detector is heuristic and does not detect every extraction failure. Table/formula extraction is not specialized. General-purpose embeddings can miss technical distinctions. Bounded generator context and the small model can limit long explanations and reasoning; strict supporting-quotation checks can also cause conservative refusals. Similarity thresholds need calibration on development questions. Book/page provenance is verified, but relevance needs human assessment. Prompt text can contain instructions. The model treats textbook notes as untrusted data, and the application rejects untraceable citations, but this does not solve semantic prompt injection completely.

Future work includes reviewed OCR, stronger domain retrieval, multi-passage evidence checking, coordinator-approved model upgrades and integration through the shared retrieval interface. LoRA and compatible adapter merging are research possibilities only; neither was executed here.

## Two-person contribution plan

Student 1 leads manifest validation, PDF processing, chunking, embeddings and index construction. Student 2 leads generation, citation verification, UI and evaluation tooling. Both review each other's work, annotate and cross-check questions, verify citations, edit this report and rehearse the full pipeline. [Replace plan with actual contributions before submission.]

## Conclusion

The repository implements a modular local Transformer RAG baseline with explicit evidence traceability. Academic claims about its 15-book coverage and answer quality must be completed only after approved data ingestion and reviewed evaluation. [Update with measured outcomes before submission.]

## Live library and presentation update

The current interface watches the local book folder every 20 seconds. It updates the local keyword index on file changes and reuses cached extraction only after checking the unchanged PDF hash. The library contains 35 PDFs representing 5 distinct books and 9,867 excerpts at the time of this update; these are local processing counts, not coordinator approval or evaluation scores. The FAISS index has a freshness check and automatically rebuilds in the background when its embedding model is cached; explanations use freshly synced keyword notes during preparation. Model download and real-inference verification status are recorded in verification.md.
