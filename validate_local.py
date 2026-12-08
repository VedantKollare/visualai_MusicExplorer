"""Check real cached features and query preprocessing; do not infer retrieval quality."""
import argparse
import json
import time

import numpy as np

from music_genome.dataset import manifest_fingerprint
from music_genome.explorer import Explorer, initial_state
from music_genome.features import load_features
from music_genome.settings import CACHE, ROOT


def validate(models, image_prefix=""):
    explorer = Explorer()
    report = {"tracks": len(explorer.tracks), "manifest_sha256": manifest_fingerprint(explorer.tracks),
              "library_songs": len(explorer.song_choices()), "models": {}}
    for model in models:
        matrix, config = load_features(model, explorer.tracks)
        np.testing.assert_allclose(np.linalg.norm(matrix, axis=1), 1, atol=1e-5)
        # Bound diagnostic comparisons; retrieval never needs an N-by-N matrix.
        sample = matrix[:min(128, len(matrix))]
        pairwise = sample @ sample.T
        off_diagonal = pairwise[~np.eye(len(sample), dtype=bool)]
        track = explorer.tracks[0]
        start = time.perf_counter()
        example = explorer.retrieve(model, {"kind": "example", "value": track.track_id})
        example_time = time.perf_counter() - start
        assert len(example) == len(explorer.tracks) - 1
        assert track.track_id not in dict(example)
        audio = explorer.retrieve(model, {"kind": "audio", "value": track.audio_path})
        assert audio[0][0] == track.track_id
        assert audio[0][1] > 0.9999, "Corpus and uploaded-query preprocessing must agree."
        result = {"dimensions": matrix.shape[1], "revision": config["revision"],
                  "mean_sampled_cross_track_cosine": float(off_diagonal.mean()) if len(off_diagonal) else None,
                  "diagnostic_sample_size": len(sample),
                  "example_query_seconds_including_cache_load": example_time,
                  "same_excerpt_audio_query_top1": audio[0], "example_top3": example[:3]}
        # Check alignment at several positions, including the final grid page.
        probes = [explorer.tracks[i] for i in sorted({0, len(explorer.tracks) // 2, len(explorer.tracks) - 1})]
        probe_results = []
        for probe in probes:
            library = explorer.audio_query("Library song", probe.track_id)
            assert probe.track_id not in dict(explorer.retrieve(model, library))
            uploaded = explorer.audio_query("Audio file", audio_path=probe.audio_path)
            own = explorer.retrieve(model, uploaded)[0]
            assert own[0] == probe.track_id and own[1] > 0.9999
            probe_results.append({"track_id": probe.track_id, "self_similarity": own[1]})
        result["query_alignment_probes"] = probe_results
        if model == "CLAP":
            text = explorer.retrieve(model, {"kind": "text", "value": "slow instrumental piano music"})
            assert len(text) == len(explorer.tracks)
            assert all(np.isfinite(score) for _, score in text)
            assert np.std([score for _, score in text]) > 1e-6
            result["text_query_top3"] = text[:3]
            # Unrelated captions should not collapse to the same embedding.
            encoder = explorer.encoders[model]
            first = encoder.encode_text("fast distorted heavy metal guitar and loud drums")
            second = encoder.encode_text("soft calm solo acoustic piano lullaby")
            caption_cosine = float(first @ second)
            assert caption_cosine < 0.95, "Near-constant text vectors: check checkpoint weights."
            result["contrasting_caption_cosine"] = caption_cosine
        report["models"][model] = result
    state = initial_state()
    state["page"] = (len(explorer.tracks) + 15) // 16
    report["grid_pages"] = state["page"]
    for layout in ("Raster", "Hilbert"):
        state["layout"] = layout
        page = explorer.build(state)[0]
        assert page.page == page.pages == state["page"]
        assert len(page.cells) == len(explorer.tracks) - (page.pages - 1) * 16
    # Export actual metadata grids as repository visuals, without distributing audio.
    destination = ROOT / "docs" / "images"
    destination.mkdir(parents=True, exist_ok=True)
    for layout in ("Raster", "Hilbert"):
        state = initial_state()
        state["layout"] = layout
        explorer.build(state)[0].image.save(destination / f"{image_prefix}{layout.lower()}_grid.png")
    (CACHE / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="+", choices=["CLAP", "MERT"], default=["CLAP"])
    parser.add_argument("--image-prefix", default="")
    args = parser.parse_args()
    validate(args.models, args.image_prefix)

