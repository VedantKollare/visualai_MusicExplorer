"""Check catalog paging and library queries across many stable IDs."""
from dataclasses import replace

import numpy as np
import pytest

from music_genome.explorer import Explorer, initial_state
from music_genome.similarity import normalise


def test_500_track_library_query_and_last_page(tracks):
    pilot = [replace(tracks[i % len(tracks)], track_id=f"pilot_{i:03}") for i in range(500)]
    explorer = Explorer(pilot)
    explorer.features["CLAP"] = normalise(np.random.default_rng(42).normal(size=(500, 8))), {}
    choices = explorer.song_choices()
    assert len(choices) == 500 and len({value for _, value in choices}) == 500
    query = explorer.audio_query("Library song", pilot[-1].track_id)
    assert query == {"kind": "example", "value": pilot[-1].track_id}
    matches = explorer.retrieve("CLAP", query)
    assert len(matches) == 499 and pilot[-1].track_id not in dict(matches)
    state = initial_state()
    state["page"] = 32
    for layout in ("Raster", "Hilbert"):
        state["layout"] = layout
        page = explorer.build(state)[0]
        assert page.pages == 32 and len(page.cells) == 4
        assert set(page.cells.values()) == {track.track_id for track in pilot[-4:]}


def test_audio_sources_validate_input(tracks):
    explorer = Explorer(tracks)
    query = explorer.audio_query("Audio file", audio_path=tracks[0].audio_path)
    assert query == {"kind": "audio", "value": tracks[0].audio_path}
    for source, kwargs in [("Library song", {}), ("Library song", {"song_id": "missing"}),
                           ("Audio file", {}), ("Invalid source", {})]:
        with pytest.raises(ValueError):
            explorer.audio_query(source, **kwargs)

