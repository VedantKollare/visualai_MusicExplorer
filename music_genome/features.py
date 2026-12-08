"""Save embeddings together with their identity and preprocessing information."""
import json
import hashlib
from importlib.metadata import version

import numpy as np

from .dataset import manifest_fingerprint
from .settings import CACHE, MODELS, REVISIONS
from .similarity import normalise


class FeatureJournal:
    """Checkpoint each track so a long extraction resumes without repeating work."""

    def __init__(self, root, config):
        signature = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16]
        self.root = root / f"{config['model'].lower()}_{signature}"
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "config.json").write_text(json.dumps(config, indent=2) + "\n")

    def identity(self, track):
        return {"track_id": track.track_id, "audio_sha256": track.audio_sha256,
                "start": track.excerpt_start_s, "duration": track.excerpt_duration_s}

    def path(self, track):
        # Hash the identity instead of using arbitrary IDs as filesystem paths.
        key = hashlib.sha256(json.dumps(self.identity(track), sort_keys=True).encode()).hexdigest()
        return self.root / f"{key}.npz"

    def load(self, track):
        path = self.path(track)
        if not path.exists():
            return None
        with np.load(path, allow_pickle=False) as data:
            if json.loads(str(data["identity"])) != self.identity(track):
                raise ValueError(f"Wrong checkpoint identity for {track.track_id}")
            vector = normalise(data["vector"])
        if vector.ndim != 1:
            raise ValueError(f"Invalid feature checkpoint for {track.track_id}")
        return vector

    def save(self, track, vector):
        path = self.path(track)
        temporary = path.with_suffix(".tmp")
        with temporary.open("wb") as stream:
            np.savez_compressed(stream, identity=json.dumps(self.identity(track)), vector=normalise(vector))
        temporary.replace(path)


def cache_path(model):
    if model not in MODELS:
        raise ValueError(f"Unknown model: {model}")
    return CACHE / f"{model.lower()}_embeddings.npz"


def save_features(path, tracks, matrix, config):
    """Write one complete cache atomically; never save partial extraction."""
    path.parent.mkdir(parents=True, exist_ok=True)
    matrix = normalise(matrix)
    if matrix.ndim != 2 or matrix.shape[0] != len(tracks):
        raise ValueError("Feature rows do not match the manifest.")
    info = {**config, "manifest_sha256": manifest_fingerprint(tracks), "dimensions": matrix.shape[1],
            "cache_schema_version": 2, "valid_tracks": len(tracks), "metric": "cosine similarity",
            "score_order": "descending", "dependency_versions": {name: version(name) for name in
                ("numpy", "scipy", "soundfile", "torch", "transformers")}}
    temporary = path.with_suffix(".tmp")
    with temporary.open("wb") as stream:
        np.savez_compressed(stream, track_ids=[t.track_id for t in tracks], embeddings=matrix,
                            config=json.dumps(info))
    temporary.replace(path)


def load_features(model, tracks):
    """Align cache rows by ID and reject stale or incompatible caches."""
    path = cache_path(model)
    if not path.exists():
        raise ValueError(f"No {model} cache. Run python extract_features.py --model {model}.")
    with np.load(path, allow_pickle=False) as cache:
        ids, matrix = cache["track_ids"].tolist(), cache["embeddings"]
        config = json.loads(str(cache["config"]))
    expected = [t.track_id for t in tracks]
    if len(set(ids)) != len(ids) or set(ids) != set(expected):
        raise ValueError("Feature IDs do not match the manifest. Extract features again.")
    if config["manifest_sha256"] != manifest_fingerprint(tracks):
        raise ValueError("Audio or excerpt settings changed. Extract features again.")
    if config["model"] != model or config["checkpoint"] != MODELS[model] or config["version"] != 1:
        raise ValueError("Wrong model or preprocessing version in cache.")
    if config.get("revision") != REVISIONS[model]:
        raise ValueError("Model revision changed. Extract features again.")
    if matrix.shape != (len(ids), config["dimensions"]):
        raise ValueError("Feature cache has an invalid shape.")
    lookup = {track_id: i for i, track_id in enumerate(ids)}
    return normalise(matrix[[lookup[track_id] for track_id in expected]]), config

