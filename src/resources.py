"""Portable, dependency-free efficiency measurements; no inferred accuracy scores."""
import os
import platform
import shutil
import sys
from pathlib import Path
from .config import ROOT, resolve, cached_model_path


def peak_process_ram_bytes():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        if psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            return counters.PeakWorkingSetSize
        return None
    try:
        import resource
        size = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return int(size if sys.platform == "darwin" else size * 1024)
    except (ImportError, OSError):
        return None


def conditions(cfg):
    models = {}
    for key in ("embedding", "generation"):
        cached = cached_model_path(cfg[key], embedding=key == "embedding")
        weights = Path(cached) / "model.safetensors" if cached else None
        models[key] = {"model": cfg[key]["model"], "revision": cfg[key]["revision"],
                       "cached_before_run": bool(cached), "weight_bytes": weights.stat().st_size if weights and weights.exists() else None}
    index_bytes = None
    folder = resolve(cfg["index_dir"])
    try:
        generation = (folder / "CURRENT").read_text().strip()
        if len(generation) == 32 and all(c in "0123456789abcdef" for c in generation):
            index_bytes = sum(p.stat().st_size for p in (folder / generation).iterdir() if p.is_file())
    except OSError:
        pass
    return {"os": platform.platform(), "python": platform.python_version(), "cpu": platform.processor(),
            "logical_cpu_count": os.cpu_count(), "free_disk_bytes": shutil.disk_usage(ROOT).free,
            "models": models, "current_semantic_index_bytes": index_bytes,
            "memory_scope": "Peak resident/working-set bytes for this process since startup; includes model/index loading, excludes child processes"}
