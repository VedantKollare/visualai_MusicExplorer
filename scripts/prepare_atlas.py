"""Prepare both full-corpus CLAP layouts without starting a Streamlit server."""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.dataset import load_manifest
from music_genome.features import load_features
from music_genome.projections import compute_projection, projection_path, projection_spec


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--methods", nargs="+", choices=["UMAP", "t-SNE"], default=["UMAP", "t-SNE"])
    args = parser.parse_args()
    tracks = load_manifest()
    matrix, config = load_features("CLAP", tracks)
    for method in args.methods:
        spec = projection_spec(tracks, matrix, config, method)
        start = time.perf_counter()
        print(f"Preparing {method}: {len(tracks)} real CLAP vectors", flush=True)
        xy = compute_projection(tracks, matrix, spec)
        print(f"{method}: {xy.shape}, {time.perf_counter() - start:.2f}s, {projection_path(spec)}", flush=True)
