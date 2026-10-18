# Optional research only

No LoRA training or model merging has been executed. The working application uses only pretrained weights.

If time and hardware permit, create a separate environment with coordinator-approved PEFT and Transformers versions. Split reviewed, permission-cleared examples into training, validation and held-out sets by source/topic to reduce leakage. Freeze the base model and train low-rank adapter matrices for selected attention projections. Record base commit, tokenizer, dataset hashes, adapter configuration, seed and hardware. Compare retrieval, human correctness, refusals and latency against this baseline using the same held-out questions. Do not tune on the final evaluation set.

Merging an adapter into its exact base weights is different from combining unrelated models. Weight merging requires compatible architecture, tensor shapes, tokenizer/vocabulary and base lineage. Two students' subject expertise should initially be integrated through the standardized retrieval interface; averaging incompatible model weights is not a valid integration strategy.
