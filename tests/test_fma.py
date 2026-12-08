"""Check partial downloads, deterministic selection and absent FMA labels."""
import csv
import io
import json
from dataclasses import asdict, replace
from zipfile import ZIP_DEFLATED, ZipFile

import pytest

from music_genome import remote_zip
from music_genome.dataset import filter_tracks, load_manifest, metadata, tag_choices
from music_genome.explorer import Explorer, initial_state
from music_genome.exports import collection_csv
from music_genome.fma import pilot_candidates, read_catalog


def test_full_catalog_preserves_missing_and_unfamiliar_licences(tmp_path):
    (tmp_path / "genres.csv").write_text("genre_id,title\n12,Rock\n")
    keys = [("", ""), ("set", "subset"), ("track", "license"), ("track", "genre_top"),
            ("track", "genres_all"), ("track", "title"), ("artist", "name"), ("artist", "id"), ("album", "title")]
    with (tmp_path / "tracks.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow([a for a, _ in keys])
        writer.writerow([b for _, b in keys])
        writer.writerow(["track_id", *([""] * (len(keys) - 1))])
        for index, licence in enumerate(["Attribution", "", "Art Libre"], 1):
            writer.writerow([index, "small", licence, "Rock", "[12]", "Title", "Artist", "7", "Album"])
    assert len(list(read_catalog(tmp_path))) == 1
    full = list(read_catalog(tmp_path, include_unlicensed=True))
    assert len(full) == 3 and full[1]["licence"] == ""
    assert full[2]["licence"] == "Art Libre"
    assert full[0]["member"] == "fma_small/000/000001.mp3"


def test_remote_zip_reads_only_requested_ranges(monkeypatch):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("pilot.mp3", b"selected clip" * 100)
        archive.writestr("other.mp3", bytes(range(256)) * 100)
    body, requests = buffer.getvalue(), []

    def open_request(request, timeout):
        response = io.BytesIO()
        response.headers = {"Content-Length": str(len(body)), "ETag": '"fixed"'}
        if request.get_method() == "HEAD":
            return response
        start, end = map(int, request.get_header("Range").removeprefix("bytes=").split("-"))
        requests.append((start, end))
        response = io.BytesIO(body[start:end + 1])
        response.status = 206
        response.headers = {"Content-Range": f"bytes {start}-{end}/{len(body)}"}
        return response

    monkeypatch.setattr(remote_zip, "urlopen", open_request)
    with remote_zip.RemoteZip("https://example.test/large.zip") as archive:
        assert archive.read("pilot.mp3") == b"selected clip" * 100
        assert archive.identity()["downloaded_bytes"] < len(body)
    assert requests and all(start >= 0 and end < len(body) for start, end in requests)


def test_range_reader_refuses_full_download_and_oversize(monkeypatch):
    def open_request(request, timeout):
        response = io.BytesIO(b"unexpected full body")
        response.status = 200
        response.headers = {"Content-Length": str(8 * 1024**3)}
        return response

    monkeypatch.setattr(remote_zip, "urlopen", open_request)
    reader = remote_zip.RangeReader("https://example.test/large.zip")
    with pytest.raises(ValueError, match="partial download"):
        reader.read(10)
    with pytest.raises(ValueError, match="32 MiB"):
        reader.read()
    assert reader.bytes_received == 0


def test_pilot_selection_is_repeatable_and_bounded():
    rows = [{"genre_top": str(genre), "source_track_id": f"{index:06d}", "artist_id": str(index)}
            for genre in range(8) for index in range(12)]
    first = pilot_candidates(rows)
    assert first == pilot_candidates(rows[::-1])
    assert first != pilot_candidates(rows, seed=17)
    with pytest.raises(ValueError, match="confirmation"):
        pilot_candidates(rows, per_genre=1000)
    with pytest.raises(ValueError, match="eight"):
        pilot_candidates(rows[:12])


def test_unknown_tags_survive_manifest_filter_render_and_export(tracks, tmp_path):
    track = replace(tracks[0], instrument_tags=None, mood_tags=None)
    path = tmp_path / "metadata.csv"
    row = asdict(track)
    for field in ("genre_tags", "instrument_tags", "mood_tags"):
        row[field] = json.dumps(row[field])
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=row)
        writer.writeheader()
        writer.writerow(row)
    loaded = load_manifest(path)
    assert loaded[0].instrument_tags is None
    assert metadata(loaded[0])["mood_tags"] == "Unavailable"
    assert tag_choices(loaded, "Mood") == [("All tags", "")]
    assert filter_tracks(loaded, "test", "Mood") == loaded
    assert filter_tracks(loaded, "", "Instrument", "piano") == []
    explorer = Explorer(loaded)
    assert len(explorer.build(initial_state())[0].cells) == 1
    assert track.track_id in collection_csv(explorer, initial_state())
