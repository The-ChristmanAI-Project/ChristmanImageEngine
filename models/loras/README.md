# Per-Being LoRA Weights

Drop SDXL LoRA `.safetensors` files here using the names in `engine/lora_registry.py`:

- `vega.safetensors`
- `alphavox.safetensors`
- `sierra.safetensors`
- etc.

If a being's file is missing, ChristmanImageEngine still runs on SDXL base + `PromptBrain` being/style suffixes.