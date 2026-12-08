"""Person 3 offline extraction: feature images for STFT/Mel/CQT, then HOG and LBP caches.

Run once per corpus (resumes from per-track checkpoints); the apps only read the caches.
"""
import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import psutil

from music_genome.dataset import load_manifest
from music_genome.spectro import descriptors, store, transforms


def log_failure(rows, track_id, stage, error):
    rows.append({"track_id": track_id, "stage": stage, "error": str(error)})


def compute(path):
    """Worker: decode once and build the three feature images; errors come back as text."""
    began = time.perf_counter()
    try:
        images, valid_s = transforms.feature_images(path)
        return images, valid_s, time.perf_counter() - began, None
    except (ValueError, OSError, RuntimeError) as exc:
        return None, None, None, str(exc)


def extract(rebuild=False, tracks=None, workers=1):
    tracks = tracks if tracks is not None else load_manifest()
    journal = store.ImageJournal()
    start, peak_rss = time.perf_counter(), psutil.Process().memory_info().rss
    images = {name: {} for name in transforms.TRANSFORMS}
    valid, failures, resumed = {}, [], 0
    timings = []

    def keep(track, cached):
        for name in transforms.TRANSFORMS:
            images[name][track.track_id] = cached[0][name]
        valid[track.track_id] = cached[1]

    # Stage 1a: reuse checkpoints; collect tracks that still need work.
    pending = []
    for track in tracks:
        try:
            cached = None if rebuild else journal.load(track)
        except (ValueError, OSError) as exc:
            cached = None
            print(f"Ignoring bad checkpoint for {track.track_id}: {exc}", flush=True)
        if cached is None:
            pending.append(track)
        else:
            resumed += 1
            keep(track, cached)

    # Stage 1b: one decode per track -> three uint8 feature images, checkpointed as they finish.
    pool = ProcessPoolExecutor(max_workers=workers) if workers > 1 else None
    results = pool.map(compute, [t.audio_path for t in pending], chunksize=4) if pool else map(
        compute, [t.audio_path for t in pending])
    for index, (track, (found, valid_s, seconds, error)) in enumerate(zip(pending, results), 1):
        if error:
            log_failure(failures, track.track_id, "transform", error)
        else:
            journal.save(track, found, valid_s)
            keep(track, (found, valid_s))
            timings.append(seconds)
        peak_rss = max(peak_rss, psutil.Process().memory_info().rss)
        if len(pending) <= 50 or index % 200 == 0 or index == len(pending):
            print(f"images {index}/{len(pending)} new · {resumed} resumed · {len(failures)} failed", flush=True)
    if pool:
        pool.shutdown()

    # Stage 2: save each transform's image stack in manifest order.
    for name in transforms.TRANSFORMS:
        ids = [t.track_id for t in tracks if t.track_id in images[name]]
        stack = np.stack([images[name][i] for i in ids]) if ids else np.zeros((0, *transforms.IMAGE_SHAPE), np.uint8)
        store.save_transform_images(name, ids, stack, [valid[i] for i in ids], tracks)

    # Stage 3: HOG and LBP for every transform; a failed pair is logged individually.
    descriptor_seconds = {}
    for representation in store.REPRESENTATIONS:
        transform, descriptor = store.split(representation)
        began, ids, rows = time.perf_counter(), [], []
        for track in tracks:
            if track.track_id not in images[transform]:
                continue
            try:
                rows.append(descriptors.describe(images[transform][track.track_id], descriptor))
                ids.append(track.track_id)
            except ValueError as exc:
                log_failure(failures, track.track_id, representation, exc)
        if not rows:
            raise ValueError(f"No valid {representation} features; see failures.jsonl.")
        store.save_features(representation, ids, np.stack(rows), tracks)
        descriptor_seconds[representation] = time.perf_counter() - began
        print(f"{representation}: {len(ids)} tracks · {rows[0].shape[0]} dimensions", flush=True)

    # Record failures, timings and storage so the pilot reports measured numbers.
    store.write_atomic(store.ROOT / "failures.jsonl",
                       lambda stream: stream.write("".join(json.dumps(r) + "\n" for r in failures).encode()))
    sizes = {path.relative_to(store.ROOT).as_posix(): path.stat().st_size
             for path in store.ROOT.rglob("*.npy")}
    report = {"tracks": len(tracks), "failures": len(failures), "resumed_tracks": resumed,
              "elapsed_seconds": time.perf_counter() - start,
              "image_seconds_per_new_track": float(np.mean(timings)) if timings else None,
              "descriptor_seconds": descriptor_seconds, "sampled_peak_rss_mb": peak_rss / 1024**2,
              "cache_bytes": sizes, "checkpoint_bytes": sum(p.stat().st_size for p in journal.root.glob("*.npz")),
              "device": "cpu", "workers": workers, "transform_config": transforms.TRANSFORM_CONFIG,
              "dependency_versions": store.dependency_versions()}
    store.write_json(store.ROOT / "benchmark.json", report)
    print(json.dumps({k: v for k, v in report.items() if k not in ("transform_config", "cache_bytes")}, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true", help="Recompute every image instead of resuming.")
    parser.add_argument("--workers", type=int, default=1, help="Parallel decoding processes (CPU cores).")
    arguments = parser.parse_args()
    extract(arguments.rebuild, workers=arguments.workers)
