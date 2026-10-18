from pathlib import Path
import json
import os
import re
import yaml

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("HF_HOME", str(ROOT / ".model-cache"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
# The application uses CPU inference. Avoid scanning every installed package for
# optional third-party device plugins, which can stall on OneDrive placeholders.
os.environ.setdefault("TORCH_DEVICE_BACKEND_AUTOLOAD", "0")


def load_settings(path=None):
    path = resolve(path) if path else ROOT / "config/settings.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    if cfg.get("mode", "submission") not in ("development", "submission"):
        raise ValueError("mode must be development or submission")
    for name in ("embedding", "generation"):
        if not re.fullmatch(r"[0-9a-f]{40}", cfg[name]["revision"]):
            raise ValueError(f"{name}: specify an exact 40-character model commit")
    if not 0 <= cfg["overlap_tokens"] < cfg["chunk_tokens"]:
        raise ValueError("Require 0 <= overlap_tokens < chunk_tokens")
    if cfg["retrieval"]["top_k"] < 1:
        raise ValueError("top_k must be positive")
    cfg["generation"].setdefault("attribution_embedding", dict(cfg["embedding"]))
    return cfg


def resolve(path):
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def cached_model_path(settings, embedding=False):
    """Prefer a complete exact-commit snapshot so warm startup needs no network."""
    folder = Path(os.environ["HF_HOME"]) / "hub" / ("models--" + settings["model"].replace("/", "--")) / "snapshots" / settings["revision"]
    required = ["config.json", "model.safetensors", "tokenizer_config.json", "tokenizer.json"]
    if embedding:
        required += ["modules.json", "1_Pooling/config.json"]
    return str(folder) if all((folder / name).is_file() for name in required) else None


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
