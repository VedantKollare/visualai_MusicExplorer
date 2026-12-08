"""Benchmark available devices against the real pilot's CPU feature cache."""
import json
import os
import sys
import time
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["MUSIC_GENOME_DATA"] = "data/fma_pilot"
os.environ["MUSIC_GENOME_CACHE"] = "cache/fma_pilot"
os.environ["HF_HUB_OFFLINE"] = "1"

import numpy as np
import torch

from music_genome.dataset import load_manifest
from music_genome.encoders import AudioEncoder
from music_genome.features import load_features
from music_genome.settings import ROOT


def check():
    tracks = load_manifest()
    report = {"mps_available": torch.backends.mps.is_available(), "cuda_available": torch.cuda.is_available(),
              "cpu_threads": torch.get_num_threads(), "benchmarks": {}}
    devices = ["cpu"] + (["mps"] if report["mps_available"] else [])
    for model in ("CLAP", "MERT"):
        matrix, _ = load_features(model, tracks)
        for device, window_batch_size in product(devices, (1, 3)):
            encoder = AudioEncoder(model, device, window_batch_size=window_batch_size)
            start = time.perf_counter()
            vectors = np.stack([encoder.encode_audio(track.audio_path) for track in tracks[:3]])
            elapsed = time.perf_counter() - start
            cosine = np.sum(vectors * matrix[:3], axis=1)
            result = {"seconds_per_track": elapsed / 3, "minimum_cosine_with_cpu_cache": float(cosine.min()),
                      "max_abs_difference": float(np.abs(vectors - matrix[:3]).max())}
            if result["minimum_cosine_with_cpu_cache"] < 0.9999:
                raise ValueError(f"Device changes the feature space: {model}/{device}: {result}")
            report["benchmarks"][f"{model}/{device}/batch{window_batch_size}"] = result
            print(model, device, window_batch_size, result, flush=True)
            del encoder
            if device == "mps":
                torch.mps.empty_cache()
    (ROOT / "cache" / "compute_validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    check()
