# Implementation guide

1. Confirm the assignment standards with the coordinator. No official PDF was present during initial implementation. Record the approved group ID and exact model commits.
2. Set up Python 3.11 with the README commands. Use a local virtual environment and record the resolved dependency set after successful installation.
3. Run the original demo PDF workflow before adding books. This isolates software problems from textbook extraction problems.
4. Complete the manifest from the actual books. Leave ISBN unset if not verified. Coordinator approval and permission to access a book are separate from permission to redistribute it. Keep PDFs private unless redistribution is explicitly permitted.
5. Build the index. A missing or corrupt PDF is an error. Empty PDFs require OCR. Sparse pages are reported and block publication unless explicitly reviewed and accepted. Text-rich pages may still have layout errors; inspect tables, columns, code and formulas manually.
6. Confirm PDF physical page mappings. Printed page labels can differ. The standardized page field means physical PDF page, one-based.
7. Test retrieval before generation: inspect five returned passages for known questions. Every passage should have complete metadata and a stable ID within that index generation.
8. Open Streamlit, inspect status, ask known and unsupported questions, expand citations, inspect the PDF page and reset the conversation. Treat similarity as a ranking score, never a probability of correctness.
9. Annotate 30–50 questions and gold pages. Keep threshold/chunk tuning questions separate from the final report dataset. Freeze the final configuration before evaluation.
10. Run evaluation, conduct human review, document actual results and limitations and prepare the two-person demonstration.

Files are rooted relative to the project directory except manifest PDF paths, which are rooted relative to the manifest file. `src/config.py` resolves configured paths. A custom configuration is accepted by the index CLI, evaluator and UI. All future subject adapters should preserve the standardized retrieval schema.

The index records full settings and source PDF hashes. Re-ingestion after text or OCR changes can alter chunk IDs; do not reuse old gold chunk references without review. Evaluation gold annotations use book/page pairs to reduce sensitivity to chunk boundary changes. Keep index generations with the final evaluation for reproducibility, subject to book permissions.

Default explanations can paraphrase and combine relevant notes from several books. The application checks source tags and stored evidence, with conservative attribution when the model omits tags. Provenance is checked, but semantic faithfulness requires human evaluation. Source excerpts remain a separate mode. See answer_design.md for the generation contract and auto-sync behavior.
