"""Verify resumed archive bytes, checksum failures and extraction recovery."""
import hashlib
import io
import json

import numpy as np
import pytest

from music_genome import downloads, features
from music_genome.dataset import load_manifest
from music_genome.settings import MODELS, REVISIONS


def fake_server(monkeypatch, payload, status=206):
    calls = []

    def urlopen(request, timeout):
        if request.get_method() == "HEAD":
            result = io.BytesIO()
            result.headers = {"Content-Length": str(len(payload)), "ETag": '"same"'}
            return result
        start, end = map(int, request.get_header("Range").removeprefix("bytes=").split("-"))
        calls.append((start, end))
        result = io.BytesIO(payload[start:end + 1])
        result.status = status
        result.headers = {"Content-Range": f"bytes {start}-{end}/{len(payload)}"}
        return result

    monkeypatch.setattr(downloads, "urlopen", urlopen)
    return calls


def test_archive_resumes_fixed_parts_and_verifies_before_publish(tmp_path, monkeypatch):
    payload = b"abcdefghijklmnopqrstuvwxyz012345"
    checksum = hashlib.sha1(payload).hexdigest()
    destination = tmp_path / "audio.zip"
    parts = tmp_path / "audio.zip.parts"
    parts.mkdir()
    (parts / "part_0").write_bytes(payload[:5])
    plan = {"url": "https://example.test/audio.zip", "sha1": checksum, "bytes": len(payload),
            "etag": '"same"', "workers": 2}
    (parts / "plan.json").write_text(json.dumps(plan))
    calls = fake_server(monkeypatch, payload)
    downloads.download_archive(plan["url"], destination, checksum)
    assert destination.read_bytes() == payload
    assert sorted(calls) == [(5, 15), (16, 31)]
    assert not parts.exists()
    downloads.download_archive(plan["url"], destination, checksum, workers=2)
    assert len(calls) == 2


def test_wrong_checksum_never_publishes_archive(tmp_path, monkeypatch):
    fake_server(monkeypatch, b"wrong archive")
    destination = tmp_path / "audio.zip"
    with pytest.raises(ValueError, match="checksum failed"):
        downloads.download_archive("https://example.test/audio.zip", destination, "0" * 40, workers=1)
    assert not destination.exists()
    assert (tmp_path / "audio.zip.parts" / "part_0").exists()


def test_server_ignoring_ranges_does_not_append_wrong_bytes(tmp_path, monkeypatch):
    fake_server(monkeypatch, b"full body", status=200)
    target = tmp_path / "part_0"
    target.write_bytes(b"f")
    with pytest.raises(ValueError, match="wrong download range"):
        downloads.fetch_range((0, 8, target), "https://example.test/audio.zip", 9, '"same"')
    assert target.read_bytes() == b"f"


def test_feature_journal_rejects_changed_inputs(tracks, tmp_path):
    from dataclasses import replace
    journal = features.FeatureJournal(tmp_path, {"model": "CLAP", "version": 1})
    journal.save(tracks[0], np.array([3, 4]))
    np.testing.assert_allclose(journal.load(tracks[0]), [.6, .8])
    assert journal.load(replace(tracks[0], audio_sha256="changed")) is None
    assert features.FeatureJournal(tmp_path, {"model": "CLAP", "version": 2}).load(tracks[0]) is None


def test_extraction_resumes_only_failed_track(tracks, tmp_path, monkeypatch):
    import extract_features
    monkeypatch.setattr(extract_features, "CACHE", tmp_path)
    monkeypatch.setattr(features, "CACHE", tmp_path)
    monkeypatch.setattr(extract_features, "load_manifest", lambda: tracks)
    calls, fail = [], [True]

    class Encoder:
        config = {"model": "CLAP", "checkpoint": MODELS["CLAP"], "revision": REVISIONS["CLAP"], "version": 1}

        def __init__(self, *args, **kwargs):
            pass

        def encode_audio(self, path):
            calls.append(path)
            if path == tracks[7].audio_path and fail[0]:
                raise ValueError("test interrupted track")
            return np.array([1., 2., 3.])

    monkeypatch.setattr(extract_features, "AudioEncoder", Encoder)
    with pytest.raises(ValueError, match="1 CLAP tracks failed"):
        extract_features.extract()
    assert len(calls) == 20 and not features.cache_path("CLAP").exists()
    fail[0] = False
    calls.clear()
    extract_features.extract()
    assert calls == [tracks[7].audio_path]
    assert features.load_features("CLAP", tracks)[0].shape == (20, 3)
    calls.clear()
    extract_features.extract()
    assert calls == []
