# Third-party components and provenance

Model selection sources checked during implementation:

- [Sentence Transformers all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2): English sentence embeddings, Apache-2.0 model license. [Exact selected commit](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/commit/1110a243fdf4706b3f48f1d95db1a4f5529b4d41).
- [Google FLAN-T5-small selected revision](https://huggingface.co/google/flan-t5-small/tree/0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab): pretrained instruction-tuned encoder-decoder, Apache-2.0 model license.
- Published dependency releases include [Sentence Transformers 3.4.1](https://pypi.org/project/sentence-transformers/3.4.1/), [Transformers 4.48.3](https://pypi.org/project/transformers/4.48.3/), [FAISS CPU 1.10.0](https://pypi.org/project/faiss-cpu/1.10.0/) and [PyTorch 2.6.0](https://pypi.org/project/torch/2.6.0/). Existence of releases is separate from a successful installation on this environment.

Dependencies retain their respective licenses. In particular, review [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright), including its AGPL/commercial terms, before distributing an application. No third-party model weights or textbook PDFs are included in this repository. Review model and package notices when distributing dependencies.

The text embedded by `src/demo.py` is an original implementation fixture, dedicated to the public domain under CC0 for reuse in tests and demonstrations. It is not a quotation from an external textbook. No approved-book metadata or reference answers are invented.

Current local explanation generator: [Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), commit 7ae557604adf67be50417f59c2c2f167def9a775, Apache-2.0. Its official model card documents the decoder-only architecture and Transformers support. This replaces the earlier FLAN-T5 extractive baseline as the default generator; no fine-tuning was performed.
