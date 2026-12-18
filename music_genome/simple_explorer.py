"""Lightweight Gradio/native adapters using the same retrieval methods as Streamlit.

Keep the Streamlit controller untouched: handcrafted distances have their own
store and must never pass through the foundation cosine-ranking adapter.
"""

import json
from functools import cached_property
from pathlib import Path

import numpy as np

from . import handcrafted as hc
from .explorer import Explorer as BaseExplorer
from .explorer import initial_state as base_state
from .exports import collection_csv as cosine_csv
from .spectro import display, store, transforms

REPRESENTATIONS = [(store.label(name), name) for name in store.REPRESENTATIONS]
REPRESENTATIONS += [
    ("Handcrafted · weighted descriptors", "Handcrafted"),
    ("CLAP", "CLAP"),
    ("MERT", "MERT"),
]


def initial_state():
    return {
        **base_state(),
        "model": "stft_pca",
        "weights": {g: 1.0 for g in hc.GROUPS},
        "attribute_ranges": {},
    }


def matching_options(weights, ranges):
    """Validate both UI inputs before changing the active view."""
    weights = dict(zip(hc.GROUPS, map(float, weights)))
    hc.check_weights(weights)
    ranges = json.loads(ranges) if isinstance(ranges, str) else ranges
    if not isinstance(ranges, dict) or any(key not in hc.ATTRIBUTES for key in ranges):
        raise ValueError(
            "Attribute ranges must be an object keyed by the displayed attribute labels."
        )
    for bounds in ranges.values():
        if (
            not isinstance(bounds, (list, tuple))
            or len(bounds) != 2
            or not all(isinstance(v, (int, float)) and np.isfinite(v) for v in bounds)
            or bounds[0] > bounds[1]
        ):
            raise ValueError(
                "Each attribute range needs finite [minimum, maximum] values."
            )
    return weights, ranges


class Explorer(BaseExplorer):
    @cached_property
    def handcrafted(self):
        return hc.HandcraftedStore(self.tracks)

    def collection(self, state):
        state = {**initial_state(), **state}
        if state["model"] == "Handcrafted":
            return hc.collection(self.tracks, self.handcrafted, state)[:2]
        return super().collection(state)

    def build(self, state):
        state = {**initial_state(), **state}
        handcrafted = state["model"] == "Handcrafted"
        grid, summary, details, audio = super().build(
            {**state, "show_scores": not handcrafted}
        )
        if handcrafted:
            summary = summary.replace(
                "/ cosine", "/ weighted distance (lower is closer)"
            )
            details.pop("cosine_similarity", None)
            details["metric"] = "weighted calibrated group distance (lower is closer)"
            _, matches, parts = hc.collection(self.tracks, self.handcrafted, state)
            selected = state["selected_id"]
            if selected in parts:
                details["group_contributions"] = parts[selected]
                details["weighted_distance"] = dict(matches or []).get(selected)
        elif state["model"] in store.REPRESENTATIONS:
            summary = summary.replace(state["model"], store.label(state["model"]))
            summary += " · CSLS ordering; scores are raw cosine"
        return grid, summary, details, audio

    def representation_image(self, state, query=False):
        """Independent query/result pictures, including cached images without audio."""
        reference = (
            state.get("query")
            if query
            else {"kind": "example", "value": state.get("selected_id")}
        )
        if not reference or not reference.get("value") or reference["kind"] == "text":
            return None
        model = state["model"]
        if model == "Handcrafted":
            values, _, missing = self.handcrafted.query_fingerprint(reference)
            return hc.fingerprint_image(values, missing)
        if model not in store.REPRESENTATIONS:
            return None
        transform = store.split(model)[0]
        if reference["kind"] == "example":
            cached = store.load_images(transform, self.tracks).get(reference["value"])
            return display.colourise(cached[0]) if cached else None
        audio, _ = transforms.load_waveform(Path(reference["value"]))
        return display.colourise(
            transforms.images_from_waveform(audio, [transform])[0][transform]
        )

    def ranked_details(self, state):
        _, matches = self.collection(state)
        metric = (
            "weighted_distance"
            if state["model"] == "Handcrafted"
            else "cosine_similarity"
        )
        return [
            {
                "rank": i,
                "track_id": track_id,
                "song": self.lookup[track_id].label,
                metric: float(score),
            }
            for i, (track_id, score) in enumerate(matches or [], 1)
        ]


def collection_csv(explorer, state):
    if state["model"] == "Handcrafted":
        state = {**initial_state(), **state}
        ids, matches = explorer.collection(state)
        return hc.results_csv(explorer.lookup, ids, matches, state)
    return cosine_csv(explorer, state)
