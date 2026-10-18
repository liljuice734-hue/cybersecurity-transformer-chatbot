"""Resumable exact-revision downloads, with published SHA-256 verification."""
import argparse
import concurrent.futures
import hashlib
from pathlib import Path
import sys
import threading
import time
import requests
from urllib3.exceptions import HTTPError as TransportError
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import ROOT, load_settings

CHUNK = 1024 * 1024


def download(settings, workers=8):
    repo, revision = settings["model"], settings["revision"]
    print(f"Preparing {repo} at {revision}", flush=True)
    response = requests.get(f"https://huggingface.co/api/models/{repo}/revision/{revision}?blobs=true", timeout=(15, 30))
    response.raise_for_status()
    files = {f["rfilename"]: f for f in response.json()["siblings"]}
    target = ROOT / ".model-cache/hub" / ("models--" + repo.replace("/", "--")) / "snapshots" / revision
    target.mkdir(parents=True, exist_ok=True)
    small = [n for n in files if n in {"config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
             "spiece.model", "vocab.txt", "vocab.json", "merges.txt", "generation_config.json", "modules.json",
             "config_sentence_transformers.json", "sentence_bert_config.json", "1_Pooling/config.json", "LICENSE", "README.md"}]

    def exact_get(url, size, headers=None):
        for attempt in range(6):
            try:
                with requests.get(url, headers=headers or {}, stream=True, timeout=(15, 25)) as r:
                    r.raise_for_status()
                    if headers and "Range" in headers and (r.status_code != 206 or not r.headers.get("Content-Range", "").startswith(headers["Range"].replace("=", " ") + "/")):
                        raise ValueError("Server returned the wrong byte range")
                    r.raw.decode_content = True
                    chunks, remaining = [], size
                    started = time.monotonic()
                    while remaining:
                        chunk = r.raw.read(min(65536, remaining))
                        if not chunk:
                            raise ValueError("Incomplete download")
                        chunks.append(chunk)
                        remaining -= len(chunk)
                        if time.monotonic() - started > max(90, size / 15000):
                            raise TimeoutError("Download exceeded its transfer deadline")
                    return b"".join(chunks)
            except (requests.RequestException, TransportError, OSError, ValueError) as exc:
                print(f"Retry {attempt + 1}/6: {type(exc).__name__}", flush=True)
                if attempt == 5:
                    raise

    def small_file(name):
        path = target / name
        size = files[name]["size"]
        if path.is_file() and path.stat().st_size == size:
            return
        data = exact_get(f"https://huggingface.co/{repo}/resolve/{revision}/{name}", size)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(small_file, small))
    weight = files["model.safetensors"]
    size, expected = weight["size"], weight["lfs"]["sha256"]
    output = target / "model.safetensors"

    def sha256(path):
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for data in iter(lambda: stream.read(4 * CHUNK), b""):
                digest.update(data)
        return digest.hexdigest()

    if output.is_file() and output.stat().st_size == size and sha256(output) == expected:
        print("Model already cached and SHA-256 verified.", flush=True)
        return
    chunk_size = min(CHUNK, 256 * 1024) if repo == "sentence-transformers/all-MiniLM-L6-v2" else CHUNK
    parts = ROOT / ".model-cache/resumable" / repo.replace("/", "--") / revision
    if chunk_size != 1024 * 1024:
        parts = parts / f"ranges-{chunk_size}"
    parts.mkdir(parents=True, exist_ok=True)
    completed = 0
    lock = threading.Lock()
    print(f"Downloading {size / 1_000_000:.1f} MB in resumable ranges.", flush=True)

    def part(start):
        nonlocal completed
        end = min(start + chunk_size, size) - 1
        path = parts / f"{start:012d}.part"
        if not path.is_file() or path.stat().st_size != end - start + 1:
            data = exact_get(f"https://huggingface.co/{repo}/resolve/{revision}/model.safetensors?download=true&offset={start}&length={end-start+1}",
                             end - start + 1, {"Range": f"bytes={start}-{end}"})
            path.write_bytes(data)
        with lock:
            completed += end - start + 1
            if completed // (10 * CHUNK) != (completed - (end - start + 1)) // (10 * CHUNK) or completed == size:
                print(f"{repo}: {completed / size:.1%} ({completed / 1_000_000:.1f} MB)", flush=True)
        return path

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        ordered = list(pool.map(part, range(0, size, chunk_size)))
    temporary = output.with_suffix(".downloading")
    with temporary.open("wb") as stream:
        for path in ordered:
            stream.write(path.read_bytes())
    if sha256(temporary) != expected:
        raise ValueError("Downloaded model does not match its published SHA-256; do not load it")
    temporary.replace(output)
    print("Model complete and SHA-256 verified.", flush=True)


def main():
    global CHUNK
    parser = argparse.ArgumentParser()
    parser.add_argument("--generation-only", action="store_true")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--chunk-kb", type=int, default=1024)
    args = parser.parse_args()
    CHUNK = max(64, min(args.chunk_kb, 4096)) * 1024
    cfg = load_settings()
    for name in (["generation"] if args.generation_only else ["embedding", "generation"]):
        download(cfg[name], max(1, min(args.workers, 16)))


if __name__ == "__main__":
    main()
