"""Person 3 checks (P3-T1 to P3-T7) on synthetic signals; mechanics only, not retrieval quality."""
import json

import numpy as np
import pytest
import soundfile as sf

import extract_spectrograms
from music_genome.explorer import Explorer, initial_state
from music_genome.grid import TILE
from music_genome.spectro import descriptors, display, store, transforms

SR = transforms.SAMPLE_RATE


@pytest.fixture
def spectro_cache(tmp_path, monkeypatch, tracks):
    """Build all six caches for six fixture tones inside a temporary cache root."""
    monkeypatch.setattr(store, "ROOT", tmp_path / "spectrogram")
    subset = tracks[:6]
    extract_spectrograms.extract(tracks=subset)
    return subset


def tone(path, frequency, seconds=3.0, rate=SR, channels=1):
    signal = 0.3 * np.sin(2 * np.pi * frequency * np.arange(int(rate * seconds)) / rate)
    sf.write(path, np.stack([signal] * channels, axis=1) if channels > 1 else signal, rate)
    return path


def test_p3_t1_known_tone_localises_in_frequency(tmp_path):
    audio, valid_s = transforms.load_waveform(tone(tmp_path / "a440.wav", 440))
    assert valid_s == pytest.approx(3.0)
    import librosa
    middle = slice(10, 100)  # frames inside the tone, away from edges
    stft = transforms.native_transform(audio, "stft")
    assert abs(np.argmax(stft[:, middle].mean(axis=1)) * SR / transforms.N_FFT - 440) < SR / transforms.N_FFT
    mel = transforms.native_transform(audio, "mel")
    mel_freqs = librosa.mel_frequencies(n_mels=transforms.N_MELS, fmin=0, fmax=SR // 2)
    assert abs(mel_freqs[np.argmax(mel[:, middle].mean(axis=1))] - 440) < 40
    cqt = transforms.native_transform(audio, "cqt")
    cqt_freqs = librosa.cqt_frequencies(transforms.CQT_BINS, fmin=transforms.CQT_FMIN)
    assert abs(np.log2(cqt_freqs[np.argmax(cqt[:, middle].mean(axis=1))] / 440)) < 1 / 12
    for unit in (stft, mel, cqt):
        assert np.isfinite(unit).all() and unit.min() >= 0 and unit.max() <= 1
        image = transforms.feature_image(unit)
        assert image.shape == transforms.IMAGE_SHAPE and image.dtype == np.uint8


def test_p3_t2_silence_short_and_stereo(tmp_path):
    sf.write(tmp_path / "quiet.wav", np.full(SR, 1e-6), SR)
    with pytest.raises(ValueError, match="silent"):
        transforms.load_waveform(tmp_path / "quiet.wav")
    # Short audio keeps its valid length and is zero-padded onto the fixed timeline.
    images, valid_s = transforms.feature_images(tone(tmp_path / "short.wav", 330, seconds=1.0))
    assert valid_s == pytest.approx(1.0)
    assert images["mel"][:, -20:].max() == 0
    # Stereo with identical channels gives the same images as mono; 44.1 kHz is resampled.
    mono, _ = transforms.feature_images(tone(tmp_path / "mono.wav", 523, rate=44100))
    stereo, _ = transforms.feature_images(tone(tmp_path / "stereo.wav", 523, rate=44100, channels=2))
    for name in transforms.TRANSFORMS:
        assert np.abs(mono[name].astype(int) - stereo[name].astype(int)).max() <= 1


def test_p3_t3_six_descriptors_are_stable_unit_vectors(tmp_path):
    images, _ = transforms.feature_images(tone(tmp_path / "t.wav", 262))
    dimensions = {}
    for representation in store.REPRESENTATIONS:
        transform, descriptor = store.split(representation)
        first = descriptors.describe(images[transform], descriptor)
        second = descriptors.describe(images[transform].copy(), descriptor)
        assert np.isfinite(first).all() and np.linalg.norm(first) == pytest.approx(1, abs=1e-5)
        np.testing.assert_allclose(first, second, atol=1e-6)
        dimensions.setdefault(descriptor, set()).add(first.shape[0])
    assert dimensions == {"hog": {3780}, "lbp": {160}}
    with pytest.raises(ValueError):
        descriptors.describe(np.zeros(transforms.IMAGE_SHAPE, np.uint8), "hog")  # zero-gradient image


def test_p3_t4_features_ignore_display_rendering(tmp_path, tracks):
    images, _ = transforms.feature_images(tone(tmp_path / "t.wav", 700))
    before = {d: descriptors.describe(images["mel"], d) for d in descriptors.DESCRIPTORS}
    display.spectrogram_card(tracks[0], images["mel"], "mel", rank=1, score=0.5, selected=True)
    display.colourise(images["mel"])
    for d in descriptors.DESCRIPTORS:
        np.testing.assert_array_equal(before[d], descriptors.describe(images["mel"], d))
    with pytest.raises(ValueError):
        descriptors.describe(np.asarray(display.colourise(images["mel"])), "hog")  # RGB plot is rejected


def test_p3_t5_caches_are_separate_and_validated(spectro_cache):
    explorer = Explorer(spectro_cache)
    query = {"kind": "example", "value": spectro_cache[0].track_id}
    hog, lbp = explorer.retrieve("mel_hog", query), explorer.retrieve("mel_lbp", query)
    assert len(hog) == len(lbp) == len(spectro_cache) - 1
    assert spectro_cache[0].track_id not in dict(hog)
    assert explorer.feature_store("mel_hog")[0].shape[1] != explorer.feature_store("mel_lbp")[0].shape[1]
    # A cache built with other settings is refused with a rebuild instruction.
    spec_path = store.ROOT / "cqt_lbp" / "spec.json"
    spec = json.loads(spec_path.read_text())
    spec_path.write_text(json.dumps({**spec, "descriptor_config": {"P": 16}}))
    with pytest.raises(ValueError, match="rebuild"):
        Explorer(spectro_cache).feature_store("cqt_lbp")
    with pytest.raises(ValueError):
        store.split("mel_clap")
    # A cache from a different manifest is refused.
    with pytest.raises(ValueError, match="manifest"):
        store.load_features("mel_hog", spectro_cache[:3])


def test_p3_t6_reencoding_matches_cache_and_ranks_itself_first(spectro_cache):
    explorer = Explorer(spectro_cache)
    track = spectro_cache[2]
    for representation in store.REPRESENTATIONS:
        matrix, config = explorer.feature_store(representation)
        cached = matrix[config["track_ids"].index(track.track_id)]
        fresh = explorer.encoder(representation).encode_audio(track.audio_path)
        np.testing.assert_allclose(cached, fresh, atol=1e-5)
        top = explorer.retrieve(representation, {"kind": "audio", "value": track.audio_path})[0]
        assert top[0] == track.track_id and top[1] == pytest.approx(1, abs=1e-5)


def test_p3_t7_thumbnails_follow_the_transform(spectro_cache):
    explorer = Explorer(spectro_cache)
    pages = {}
    for representation in ("stft_hog", "mel_hog", "cqt_hog"):
        grid = explorer.build({**initial_state(), "model": representation})[0]
        assert len(grid.cells) == len(spectro_cache)
        pages[representation] = np.asarray(grid.image.crop((8, 8, 8 + TILE, 8 + TILE)))
    assert not np.array_equal(pages["stft_hog"], pages["mel_hog"])
    assert not np.array_equal(pages["mel_hog"], pages["cqt_hog"])
    # Switching only the descriptor keeps the same picture.
    same = np.asarray(explorer.build({**initial_state(), "model": "mel_lbp"})[0].image.crop((8, 8, 8 + TILE, 8 + TILE)))
    np.testing.assert_array_equal(same, pages["mel_hog"])
    figure, valid_s = display.detail_figure(spectro_cache[0].audio_path, "cqt", "fixture")
    assert valid_s == pytest.approx(1.0) and "Hz" in figure.axes[0].get_ylabel()


def test_p3_t8_benchmark_records_sizes_and_failures(spectro_cache):
    report = json.loads((store.ROOT / "benchmark.json").read_text())
    assert report["tracks"] == len(spectro_cache) and report["failures"] == 0
    assert set(report["descriptor_seconds"]) == set(store.REPRESENTATIONS)
    assert any(name.startswith("transforms/") for name in report["cache_bytes"])


def test_p3_t9_csls_offsets_are_cached_declared_and_used(spectro_cache):
    from music_genome.similarity import csls_offsets, rank
    explorer = Explorer(spectro_cache)
    matrix, config = explorer.feature_store("mel_hog")
    assert config["hubness_correction"] == store.HUBNESS_CORRECTION
    # Offsets are stored with the features and follow the manifest row order.
    np.testing.assert_allclose(config["csls_offsets"],
                               csls_offsets(matrix, store.HUBNESS_CORRECTION["neighbours"]), atol=1e-6)
    # Library queries rank by 2*cos - offset but still report raw cosine.
    query_id = config["track_ids"][0]
    matches = explorer.retrieve("mel_hog", {"kind": "example", "value": query_id})
    expected = rank(matrix, matrix[0], config["track_ids"], len(matrix), exclude_id=query_id,
                    offsets=config["csls_offsets"])
    assert matches == expected
    raw = dict(rank(matrix, matrix[0], config["track_ids"], len(matrix), exclude_id=query_id))
    assert all(score == pytest.approx(raw[track_id]) for track_id, score in matches)
