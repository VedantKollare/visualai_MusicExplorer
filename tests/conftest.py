"""Small synthetic signals test mechanics, never retrieval quality."""
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.dataset import Track, file_hash


@pytest.fixture
def tracks(tmp_path):
    result = []
    for i in range(20):
        path = tmp_path / f"tone_{i}.wav"
        signal = 0.2 * np.sin(2 * np.pi * (220 + 20 * i) * np.arange(8000) / 8000)
        sf.write(path, signal, 8000)
        result.append(Track(f"track_{i:03}", f"Test tone {i}", "Test fixture", "", ("test",), (), (),
                            str(path), str(path), 0, 1, "synthetic test fixture", str(i),
                            "test only", file_hash(path), file_hash(path), "short"))
    return result

