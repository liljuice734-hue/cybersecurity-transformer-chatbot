# Short demonstration

1. Open the app. Show distinct-book and PDF-file counts separately, explaining that multiple chapter files can belong to one book.
2. Add a permitted test PDF to `data/books`, or replace a fixture. The watcher checks every 20 seconds; no recompilation is needed. Use Refresh library now if demonstrating immediately. Show a bad/scanned file's review message without calling it successfully processed.
3. Select Explain & combine notes after the local model is ready. Ask a question with known evidence, such as a comparison of authentication and authorization. Explain that actual source coverage depends on retrieval; do not promise every answer will use multiple books.
4. Read the direct answer and numbered citations. Expand the sources, identify the exact PDF filename and physical page, and compare the paraphrase with its evidence. Show multiple books only when the actual answer cites multiple distinct works.
5. Select Source excerpts to inspect unmodified passages. Explain that this mode works without a downloaded language model.
6. Ask an unrelated question. Show the actual refusal. Distinguish no retrieved evidence from a failure to verify the model's explanation.
7. Show the retrieval method in the sidebar. The default explanation style uses MiniLM/FAISS when current, and keyword search while background vectors catch up. Both use the same answer generator. Add a PDF and show the automatic refresh; CPU vector preparation may take several minutes.
8. Present actual evaluation results with retrieval method, question count and human review coverage. If academic evaluation has not run, say so. Each student explains one component outside their primary contribution.
