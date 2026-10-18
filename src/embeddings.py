class Embedder:
    def __init__(self, settings):
        import os
        import torch
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        from sentence_transformers import SentenceTransformer
        from .config import cached_model_path
        local = cached_model_path(settings, embedding=True)
        self.model = SentenceTransformer(local or settings["model"],
                                         revision=None if local else settings["revision"],
                                         device="cpu", trust_remote_code=False, local_files_only=bool(local))
        self.tokenizer = self.model.tokenizer
        self.max_tokens = self.model.max_seq_length

    def encode(self, texts):
        import numpy as np
        if any(len(self.tokenizer.encode(t)) > self.max_tokens for t in texts):
            raise ValueError("Text exceeds embedding token limit; shorten question/chunks")
        return np.ascontiguousarray(self.model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True,
            batch_size=32, show_progress_bar=False), dtype="float32")
