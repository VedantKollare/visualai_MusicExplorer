# Vedant Kollare — Spectrogram descriptors and meta-analysis

This is **Vedant Kollare’s individual contribution guide** for the Option B Sound Atlas project. My lead area is spectrogram transforms, image descriptors and visual querying. The combined report was approved in class; individual guides distinguish each collaborator’s implementation and analysis. [Main submission README](README.md) · [Contribution map](CONTRIBUTIONS.md). Collaborators: Tejas Rao, Aryan Grang. Shared work included project planning, interface review, experimental interpretation and report discussion; the file tables below identify implementation responsibilities.

STFT, Mel and CQT represent a recording as a time-frequency array. Each transform supports four descriptor families, giving twelve retrieval spaces.

![Spectrogram query and results](docs/images/spectrogram_query_report.png)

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

Complete the [environment, dataset and shared cache setup](docs/SETUP.md) first; then run from the repository root:

```bash
.venv/bin/python scripts/fma.py spectro-extract --workers 4
.venv/bin/python scripts/fma.py spectro-validate
.venv/bin/python scripts/fma.py meta-analysis
.venv/bin/python scripts/extend_meta_fusion.py
.venv/bin/python scripts/prepare_meta_ui.py
.venv/bin/python scripts/prepare_song_correlation.py
```

Open **Querying / Exploring → Spectrogram** or **Analysis → Do representations complement each other?**. Native heatmaps use saved numeric agreement/attribute results; fusion plots show genre precision with artist exclusion. The [technical meta-analysis guide](docs/META_ANALYSIS.md) retains additional disagreement, Shapley and cost analyses. The [SQLite setup](docs/REPRESENTATION_BUNDLE.md) supports cached spectrogram queries, thumbnails, Atlas and analysis without audio.

## Submission and applications

| Deliverable | Entry point / submission link |
| --- | --- |
| Code, dataset and dependencies | [Source repository](https://github.com/tejas-n-rao/visualai_MusicExplorer), [setup/venv/download instructions](docs/SETUP.md), [requirements](requirements.txt), [dataset provenance and licence notes](docs/FMA_DOWNLOAD.md) |
| Native Python | `.venv/bin/python scripts/fma.py native` → http://127.0.0.1:8000 · [source](app_native.py) |
| Gradio | `.venv/bin/python scripts/fma.py gradio` → http://127.0.0.1:7860 · [source](app_gradio.py) |
| Streamlit | `.venv/bin/python scripts/fma.py serve` → http://127.0.0.1:8502 · [source](app_streamlit.py) |
| Approved combined report | [Combined report PDF](docs/report/sound_atlas_report.pdf) |
| Approximately three-minute showcase | [Vedant’s showcase video](https://www.youtube.com/watch?v=mokrkRqBGIs) |

Use Python 3.12 in the shared virtual environment. All three applications use the same catalogue, cached features and retrieval logic. Select a song to inspect its metadata and retrieve neighbours. Compare original, random and similarity ordering with raster, Hilbert, zigzag or spiral placement. Stop a server with Ctrl+C.

The dataset is the official **FMA Small** release (`fma_small.zip` plus `fma_metadata.zip`) from the [FMA project](https://github.com/mdeff/fma): 8,000 originals, 7,988 playable songs, and 7,987 common spectrogram-covered IDs. [Download checksums, preprocessing and exclusions](docs/FMA_DOWNLOAD.md) identify the subset. Metadata is CC BY 4.0; audio has track-specific licences. Audio, weights and caches stay outside Git.

## Observations and learning

- **What did I discover?** In the shared edit-stability study, CQT/HOG recovers 246 of 250 originals (98.4%). CLAP instead leads edited genre precision, so recording identity and genre retrieval favour different methods.
- **What changed with another representation?** STFT/Mel/CQT and HOG/LBP/pixels/PCA change which patterns remain close; grid traversal changes only where the same ranked songs appear.
- **What surprised me?** Strong full-ranking correlation does not guarantee the same nearest-ten songs. The earlier five-space agreement study illustrates this distinction.
- **What did I learn?** Numerical tensors, descriptors, ranking corrections and display colours serve separate roles. Retained PCA variance does not measure retained genre information. Near-silent exclusions and fixed-study samples limit coverage and conclusions.

Original-recording recovery by representation and edit: spectrogram descriptors respond differently to gain, pitch, tempo, noise and low-pass filtering. Each edit uses 50 queries. See the [combined report](docs/report/sound_atlas_report.pdf) for methods and limits.

## AI use disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
