# Transformer fundamentals and the actual application

Tokenization divides text into token IDs. A learned token embedding table maps each ID to a vector. The MiniLM embedding tokenizer and the Qwen generator tokenizer are distinct; input budgets are checked separately. Token embeddings inside a Transformer are different from the pooled sentence vectors used for document retrieval.

Attention computes `softmax(QKᵀ / sqrt(d_k))V`, allowing each token to incorporate information from others. Multiple heads learn different projections and relationships. Residual connections, normalization and feed-forward layers support deeper representations. Attention and dense matrix operations consume compute and memory; context length and generated answer length affect latency.

Position information provides ordering. MiniLM uses its pretrained BERT-style positional mechanisms. Qwen2.5 uses rotary positional embeddings (RoPE). The project uses these existing model mechanisms rather than designing a new Transformer.

The semantic retrieval path uses a bidirectional MiniLM encoder to produce normalized sentence vectors. FAISS performs vector search and is not itself a Transformer. The automatically refreshed keyword search uses SQLite FTS5 and does not compute Transformer embeddings; its results must be reported separately.

The explanation generator is Qwen2.5-0.5B-Instruct, a decoder-only autoregressive Transformer. Its chat template provides roles and a generation boundary. Causal attention prevents the current output position from seeing future tokens. The model predicts the explanation one token at a time, conditioned on the supplied question and textbook notes. It uses pretrained grouped-query attention and an inference key/value cache through the Transformers implementation. The previous FLAN-T5 baseline was an encoder-decoder model; it is no longer the default explanation model.

During inference, pretrained weights remain fixed. Building a document index does not train a Transformer. In this implementation, retrieved evidence goes into the prompt, and source attribution and stored-evidence checks validate the citations. The model is allowed to paraphrase; the explanation's meaning is not proven solely by a valid quotation.

Fine-tuning changes weights using examples and optimization. LoRA freezes the base weights W and learns low-rank updates BA, giving an effective `W + BA`. Neither full fine-tuning nor LoRA is required or executed here. Optional research planning remains in `experiments/lora/README.md`.

Merging an adapter into its matching base differs from combining unrelated models. Merging weights requires compatible architecture, tensor shapes, tokenizer/vocabulary and training lineage, followed by evaluation. Subject groups can integrate their retrieval interfaces without merging model weights. Raw cosine scores from different embedding models still need calibration before being combined.

The Computer Architecture connection includes CPU matrix throughput, memory bandwidth for model weights, activation storage, context-dependent attention cost and the compute/memory trade-off in exact vector search. The application uses CPU inference with a small thread limit and bounded prompts for student-laptop feasibility. Measure latency and memory on the actual submission machine rather than assuming benchmark performance.

Actually used: pretrained tokenizers, token embeddings, positional mechanisms, attention heads, causal inference for explanations, and encoder embeddings in the optional semantic path. Discussed only: scratch training, full fine-tuning, LoRA and weight merging. Keyword-only source excerpts do not use model inference.

References: [Attention Is All You Need](https://arxiv.org/abs/1706.03762), [MiniLM](https://arxiv.org/abs/2002.10957), [Qwen model card](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), [Qwen2 technical report](https://arxiv.org/abs/2407.10671), [LoRA](https://arxiv.org/abs/2106.09685).
