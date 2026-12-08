"""Run expensive model inference once, outside the interactive interfaces."""
import argparse
import json
import time

import numpy as np
import psutil

from music_genome.dataset import load_manifest
from music_genome.encoders import AudioEncoder
from music_genome.features import FeatureJournal, cache_path, load_features, save_features
from music_genome.settings import CACHE


def extract(model="CLAP", device="cpu", rebuild=False, window_batch_size=1):
    tracks = load_manifest()
    if not rebuild:
        try:
            load_features(model, tracks)
            print(f"{model}: complete matching cache already exists ({len(tracks)} tracks).")
            return
        except ValueError:
            pass
    start = time.perf_counter()
    encoder = AudioEncoder(model, device, window_batch_size=window_batch_size)
    journal = FeatureJournal(CACHE / "checkpoints", encoder.config)
    vectors = []
    failures, resumed = [], 0
    peak_rss = psutil.Process().memory_info().rss
    for index, track in enumerate(tracks):
        try:
            vector = None if rebuild else journal.load(track)
            if vector is None:
                vector = encoder.encode_audio(track.audio_path)
                journal.save(track, vector)
            else:
                resumed += 1
            vectors.append(vector)
        except (ValueError, OSError, RuntimeError) as exc:
            failure = {"model": model, "track_id": track.track_id, "error": str(exc)}
            failures.append(failure)
            with (CACHE / "extraction_failures.jsonl").open("a") as stream:
                stream.write(json.dumps(failure) + "\n")
        peak_rss = max(peak_rss, psutil.Process().memory_info().rss)
        if len(tracks) <= 50 or (index + 1) % 50 == 0 or index + 1 == len(tracks):
            print(f"{model} {index + 1}/{len(tracks)} · {resumed} resumed · {len(failures)} failed", flush=True)
    if failures:
        raise ValueError(f"{len(failures)} {model} tracks failed. Check {CACHE / 'extraction_failures.jsonl'}; completed checkpoints were preserved.")
    save_features(cache_path(model), tracks, np.stack(vectors), encoder.config)
    elapsed = time.perf_counter() - start
    report = {"model": model, "tracks": len(tracks), "elapsed_seconds": elapsed,
              "seconds_per_track_including_model_load": elapsed / len(tracks),
              "sampled_peak_rss_mb": peak_rss / 1024**2, "device": device,
              "cache_bytes": cache_path(model).stat().st_size, "config": encoder.config,
              "resumed_tracks": resumed, "window_batch_size": window_batch_size}
    (CACHE / f"{model.lower()}_benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["CLAP", "MERT"], default="CLAP")
    parser.add_argument("--device", default="cpu", choices=["cpu", "mps", "cuda"])
    parser.add_argument("--rebuild", action="store_true", help="Recompute all tracks instead of resuming checkpoints.")
    parser.add_argument("--window-batch-size", type=int, choices=range(1, 9), default=1)
    args = parser.parse_args()
    extract(args.model, args.device, args.rebuild, args.window_batch_size)

