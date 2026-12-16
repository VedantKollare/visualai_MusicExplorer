# Vedant — Spectrogram descriptors and meta-analysis

STFT, Mel and CQT represent a recording as a time-frequency array. Each transform supports four descriptor families, giving twelve retrieval spaces.

## Signal and descriptor pipeline

Decode up to 30 seconds, downmix and resample to 22.05 kHz. Reject RMS below 1e-4 and pad short clips to the fixed timeline. Convert magnitudes/power to peak-relative dB, clip to −80…0 dB, resize to 128×256 and quantize to uint8. Frequency increases by row; display code flips the array vertically.

| Descriptor | Construction | Dimensions |
| --- | --- | ---: |
| HOG | Oriented-gradient histograms | 3,780 |
| LBP | Uniform local-pattern histograms over a 4×4 grid | 160 |
| Pixels | Mean-pool 4×4 blocks and flatten | 2,048 |
| PCA | Flatten all 32,768 intensities, subtract the frozen mean, project, L2-normalize | STFT 743; Mel 1,882; CQT 1,803 |

PCA retains at least 95% of reference variance, without whitening. Queries reuse the fitted mean/components. Peak-relative scaling discards absolute recording level. Display colors and metadata stay outside feature extraction.

## Retrieval, coverage and files

Vectors are L2-normalized. Search ranks by `2 × cosine − reference_neighbour_offset`, the query-dependent part of CSLS with ten neighbours. Displayed scores remain raw cosine. Spectrogram thumbnails and query images use cached numerical tensors.

Each space covers 7,987 tracks. Near-silent `fma_072059` is recorded as unavailable. Align these IDs with CLAP and handcrafted rows for comparisons.

| Files | Purpose |
| --- | --- |
| `music_genome/spectro/{transforms,descriptors,store,pca}.py` | Numerical transforms, descriptors, provenance and frozen PCA |
| `music_genome/spectro/display.py`, `music_genome/ui/spectrogram.py` | Thumbnails, query images and shared explorer adapter |
| `extract_spectrograms.py`, `scripts/validate_spectrograms.py` | Resumable extraction and cache checks |
| `music_genome/meta.py`, `scripts/meta_analysis.py` | Cross-space agreement, attribute alignment and equal-weight fusion |
| `music_genome/analysis/meta/`, `scripts/extend_meta_fusion.py` | Shared UI integration and the three-/four-space fusion extension |

Vedant contributed the original STFT/Mel/CQT and HOG/LBP method and cross-representation study. Direct pixels, full-tensor PCA and later shared UI/fusion extensions are Tejas's integration work. See [attribution](CONTRIBUTIONS.md).

## Reproduce

```bash
.venv/bin/python scripts/fma.py spectro-extract --workers 4
.venv/bin/python scripts/fma.py spectro-validate
.venv/bin/python scripts/fma.py meta-analysis
.venv/bin/python scripts/extend_meta_fusion.py
.venv/bin/python scripts/prepare_meta_ui.py
```

Open **Querying / Exploring → Spectrogram** or **Analysis → Meta-analysis**. Native heatmaps use saved numeric agreement/attribute results; fusion plots show genre precision with artist exclusion. The report retains additional disagreement, Shapley and cost analyses. The [SQLite setup](docs/REPRESENTATION_BUNDLE.md) supports cached spectrogram queries, thumbnails, Atlas and analysis without audio.
