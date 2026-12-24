# Sound Atlas

For the project, we chose **Option B — Complex or interdisciplinary datasets**: a more ambitious audio-as-images project that turns recordings into spectrograms and compares them with handcrafted measurements and CLAP/MERT embeddings. Streamlit is the main application. Gradio and native Python also support library and uploaded-audio queries across all 15 representation spaces, with description search available through CLAP.

![Streamlit spectrogram query and nearest neighbours](docs/images/spectrogram_query.gif)

## Submission deliverables

| Deliverable                       | Submission / links                                                                                                                                                                                                                                                                        | Status                                                                                              |
| --------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| 1. GitHub code repository         | [Source code](https://github.com/tejas-n-rao/visualai_MusicExplorer), [setup and run instructions](docs/SETUP.md), [dependencies](requirements.txt), [package snapshot](requirements-lock.txt), [project visuals](docs/images/), [dataset, preprocessing and attribution](docs/FMA_DOWNLOAD.md) | Published source, setup instructions and final report available.                                   |
| 2. Native Python implementation   | [Python HTTP server](app_native.py), [browser interface](native_ui.html), [launch instructions](docs/SETUP.md#launch-the-applications)                                                                                                                                                       | Uses the shared Python virtual environment and feature caches.                                      |
| 3. Gradio application             | [Application](app_gradio.py), [launch instructions](docs/SETUP.md#launch-the-applications)                                                                                                                                                                                                  | Core queries, representation inspection, filters, layouts and exports.                              |
| 4. Streamlit application          | [Application](app_streamlit.py), [launch instructions](docs/SETUP.md#launch-the-applications)                                                                                                                                                                                               | Main explorer, dataset EDA, Atlas, similarity paths and analysis.                                   |
| 5. Visual Data Exploration Report | [Combined report PDF](docs/report/sound_atlas_report.pdf)                                                                                                                                                                                                                                  | The combined report was approved in class. Individual READMEs describe each person’s contribution. |
| 6. Three-minute showcase / pitch  | [Showcase videos](#project-showcase-videos)                                                                                                                                                                                                                                                | Individual videos are linked below by presenter.                                                    |

## Project showcase videos

| Aryan Grang                                                           | Vedant Kollare                                                         | Tejas Rao                                              |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------ |
| [Watch Aryan’s showcase](https://www.youtube.com/watch?v=Dbupl_sIT44) | [Watch Vedant’s showcase](https://www.youtube.com/watch?v=mokrkRqBGIs) | [Watch Tejas’s showcase](https://youtu.be/rL9g-vyjHyU) |

We received approval in class to submit a combined report. The individual READMEs below describe each person’s contributions. The final combined report PDF is included under `docs/report/`. The report contains the methods, experiments, findings, limitations and learning outcomes.

## Setup and dataset

We use the official **FMA Small** release: `fma_small.zip` and `fma_metadata.zip` from the [FMA project](https://github.com/mdeff/fma). The 8,000 downloaded originals yield a local playable catalogue of 7,988 tracks; spectrogram features cover 7,987. The steps below bring together setup for all three contributors' methods. Start with the environment, then choose either the SQLite bundle or the full dataset route. Run commands from the repository root.

<details>
<summary><strong>1. Python environment and dependencies</strong></summary>

Install **Python 3.12**, then:

```bash
git clone https://github.com/tejas-n-rao/visualai_MusicExplorer.git
cd visualai_MusicExplorer
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

These commands use macOS/Linux paths. On Windows, create the environment with `py -3.12 -m venv .venv`, activate it with `.venv\Scripts\Activate.ps1`, and use `python` instead of `.venv/bin/python` in the commands below.

[requirements.txt](requirements.txt) declares runtime dependencies. [requirements-lock.txt](requirements-lock.txt) is the development machine's package snapshot, not a cross-platform lock. The clean installation was verified on macOS Apple Silicon; see [results and limitations](docs/INSTALL_VERIFICATION.md).

</details>

<details>
<summary><strong>2A. SQLite download: explore without recordings</strong></summary>

[Download music_genome.sqlite from Google Drive](https://drive.google.com/file/d/1ewbFT9HP0wD7SZvrsFna2a6I4DCMAoJR/view?usp=sharing). Save it outside Git, for example at `cache/exports/music_genome.sqlite`, then launch:

```bash
.venv/bin/python scripts/representations.py serve --database cache/exports/music_genome.sqlite
```

Open http://127.0.0.1:8502. The **1.87 GB** database restores approximately **2.15 GB** of local caches on first launch; allow space for both. It contains all 15 representation spaces, metadata, thumbnails and prepared analyses. Streamlit supports library-song queries, handcrafted controls, saved CLAP descriptions, navigation and analysis. Playback and uploads require the full audio route; arbitrary new descriptions additionally require CLAP weights.

Saved Atlas coordinates depend on exact NumPy/scikit-learn/UMAP versions. To request the original package snapshot while retaining required extras:

```bash
.venv/bin/python -m pip install -r requirements-lock.txt -r requirements.txt
```

Alternatively, compute a compatible map from the bundled vectors through the Atlas interface. The clean-install verification tested `requirements.txt`, not every older snapshot version. See [bundle contents, checksums and optional exports](docs/REPRESENTATION_BUNDLE.md). This route does not require the dataset download or feature extraction below.

</details>

<details>
<summary><strong>2B. Full dataset download and preparation</strong></summary>

```bash
.venv/bin/python scripts/download_fma.py
.venv/bin/python prepare_fma.py
```

Allow approximately **18 GB** for downloading, assembly and extraction, plus space for model weights and feature caches. The downloader verifies the official archive checksums, reuses verified completed archives, resumes partial segments and CRC-checks extracted MP3s. Rerunning it does not download verified archives again. Press Ctrl+C to stop and rerun the same command to resume. A fresh download defaults to four workers; `--workers 1` through `--workers 8` are available, and a resumed download must retain its saved worker count.

The download produces `data/fma_small/audio/`, source metadata, verified archives and `download_report.json`. Preparation validates the existing recordings and writes `metadata.csv`, the complete `inventory.csv` and `preparation_report.json`. Preparation does not create feature caches. Missing-licence, undecodable and silent recordings remain recorded as exclusions rather than being replaced.

Keep audio local and preserve track-specific attribution. See [release identity, published checksums and preprocessing](docs/FMA_DOWNLOAD.md).

</details>

<details>
<summary><strong>3. Build CLAP/MERT, handcrafted and spectrogram features</strong></summary>

After preparing the full dataset, build the shared caches:

```bash
# Tejas: foundation models; first extraction acquires the pinned weights.
.venv/bin/python extract_features.py --model CLAP
.venv/bin/python extract_features.py --model MERT

# Aryan: 115 handcrafted descriptors and frozen preprocessing.
.venv/bin/python scripts/handcrafted.py extract --workers 4
.venv/bin/python scripts/handcrafted.py validate

# Vedant's spectrogram family, including the shared pixels/PCA extensions.
.venv/bin/python scripts/fma.py spectro-extract --workers 4
.venv/bin/python scripts/fma.py spectro-validate

# Check foundation caches against the prepared catalogue.
.venv/bin/python scripts/fma.py validate --models CLAP MERT

# Optional: prepare Streamlit UMAP and t-SNE maps for all representations.
.venv/bin/python scripts/prepare_atlas.py
```

The spectrogram command builds all twelve STFT/Mel/CQT × HOG/LBP/pooled-pixels/PCA spaces; corpus PCA retains 95% variance. CLAP and MERT checkpoints are pinned in [settings.py](music_genome/settings.py), downloaded into ignored `cache/huggingface/`, and shared with upload and text-query operations. CPU is the default; supported hardware can use `--device mps` or `--device cuda` on the direct foundation extraction commands. Foundation window batching supports `--window-batch-size 1` through `8`.

The direct `extract_features.py` commands allow first-time weight downloads. `scripts/fma.py` sets `HF_HUB_OFFLINE=1`, so its model extraction, uploaded-audio and arbitrary CLAP text operations need those weights already present. Unset an inherited `HF_HUB_OFFLINE=1` before first online extraction. Extraction resumes successful work; `--rebuild` is for deliberate recomputation.

All applications reuse these caches. The default STFT/PCA query view needs its feature cache, so a fresh full-data setup must finish extraction before querying. Details: [foundation features](docs/FEATURES.md), [spectrograms](docs/SPECTROGRAM.md), [complete setup](docs/SETUP.md).

</details>

<details>
<summary><strong>4. Launch Streamlit, Gradio or native Python</strong></summary>

For the full-data setup, run one command per terminal:

| Application      | Command                                    | Local address         |
| ---------------- | ------------------------------------------ | --------------------- |
| Streamlit (main) | `.venv/bin/python scripts/fma.py serve`  | http://127.0.0.1:8502 |
| Gradio           | `.venv/bin/python scripts/fma.py gradio` | http://127.0.0.1:7860 |
| Native Python    | `.venv/bin/python scripts/fma.py native` | http://127.0.0.1:8000 |

For SQLite mode, use the `representations.py serve --database ...` command in section 2A instead. Open the address printed by the selected server. Native Python serves a local HTML/JavaScript interface through the standard-library HTTP server. If port 8000 is occupied, add `--port 8001`; Gradio may choose another free port. Stop an application with Ctrl+C.

All three applications share the catalogue, features and retrieval logic. Select a song or upload audio, inspect its representation and metadata, and retrieve neighbours. CLAP also accepts a textual description. Compare original, random and similarity ordering with raster, Hilbert, zigzag and spiral placement; CSV/PNG exports are available. Streamlit additionally exposes dataset EDA, Atlas, similarity paths and the full analysis workspace.

</details>

<details>
<summary><strong>5. Optional analysis reproduction and verification</strong></summary>

Prepared results are included under [music_genome/analysis/](music_genome/analysis/). The following commands recompute the original spectrogram/meta-analysis studies and the later 100-query ranking comparison after all required caches exist:

```bash
# Original spectrogram edit study: 200 songs, distinct from the later 250-song study.
.venv/bin/python scripts/fma.py spectro-analysis --robustness 200 --workers 10
.venv/bin/python scripts/fma.py meta-analysis
.venv/bin/python scripts/extend_meta_fusion.py
.venv/bin/python scripts/prepare_meta_ui.py

# Current full-catalogue ranking comparison: 100 shared query songs.
.venv/bin/python scripts/prepare_song_correlation.py
```

These are optional, potentially expensive analyses and may replace saved results/figures. They are not needed to launch the explorer. Separate protocols and reproduction details are documented in [foundation analysis](docs/FOUNDATION_ANALYSIS.md), [stability](docs/STABILITY.md), [spectrogram analysis](docs/SPECTROGRAM_ANALYSIS.md), [meta-analysis](docs/META_ANALYSIS.md) and [ranking agreement](docs/SONG_CORRELATION.md).

To check the installation:

```bash
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
```

With native Python and Gradio running on their default ports, check ranking parity and exports:

```bash
.venv/bin/python scripts/check_simple_interfaces.py
```

The earlier clean-install run passed **187 tests with one skip**, started all three applications and checked all 15 representation rankings. It reused existing audio, model weights and caches; see [verification scope](docs/INSTALL_VERIFICATION.md) and [validation guidance](docs/VALIDATION.md). Optional development dependencies are in [requirements-dev.txt](requirements-dev.txt).

</details>

## Collaborators

| Contributor    | Lead representation family                   | Guide                            |
| -------------- | -------------------------------------------- | -------------------------------- |
| Tejas Rao      | Foundation models: CLAP and MERT             | [Tejas README](README_TEJAS.md)   |
| Aryan Grang    | Handcrafted audio descriptors                | [Aryan README](README_ARYAN.md)   |
| Vedant Kollare | Spectrogram transforms and image descriptors | [Vedant README](README_VEDANT.md) |

The individual guides describe lead responsibilities and shared experimental work, matching the contribution table in Section 6.2 of the [combined report](docs/report/sound_atlas_report.pdf).

## Representations and exploration

| Family            | Visual representation and comparison                                                            | Guide                     |
| ----------------- | ----------------------------------------------------------------------------------------------- | ------------------------- |
| Foundation models | CLAP/MERT vectors; metadata tiles; cosine similarity                                            | [Tejas](README_TEJAS.md)   |
| Handcrafted audio | 115 measured descriptors; query/result fingerprints; calibrated weighted group distance         | [Aryan](README_ARYAN.md)   |
| Spectrograms      | STFT/Mel/CQT pictures with HOG/LBP/pixels/PCA; CSLS-adjusted ordering with raw cosine displayed | [Vedant](README_VEDANT.md) |

Original, seeded random and similarity orderings share raster, Hilbert, zigzag and spiral grid traversals. Select a song, inspect its metadata or representation, and retrieve neighbours; changing traversal preserves the ranking.

Open **Analysis → Do representations complement each other?** for the [100-query Spearman study](docs/SONG_CORRELATION.md), with tabs for all methods, spectrogram methods and handcrafted ablations.

The report compares same-genre retrieval across representations and examines descriptor-group contributions. See the [combined report](docs/report/sound_atlas_report.pdf) for methods and limits.

## What the exploration answered

| Assignment question                       | Our answer, briefly                                                                                                                                                                                                              |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| What did you discover?                    | A genre-balanced collection can still be artist-imbalanced. Strong local same-genre retrieval also coexists with weak collection-wide genre clustering.                                                                          |
| What changed when visualised differently? | Spectrogram, handcrafted and CLAP views retrieve different neighbours for the same song; their Atlas maps emphasize different patterns. Figure 2 and Sections 5.1/5.3 compare them.                                              |
| What surprised you?                       | Removing repetition improved handcrafted genre precision, while equal-weight fusion performed below CLAP alone in its separate study. More information did not consistently improve retrieval.                                   |
| What did you learn?                       | Representations preserve different kinds of similarity: recovering an edited recording differs from matching its genre. Visual patterns and convincing neighbours need broader measurements and listening before generalization. |

The [report](docs/report/sound_atlas_report.pdf) provides the visual evidence, study-specific protocols and limitations; Section 6.1 brings the learning outcomes together.

![Genre retrieval comparison led by CLAP, alongside the separate handcrafted descriptor-group study](docs/images/genre_findings.png)

CLAP retrieves the most same-genre neighbours in the common 1,500-song comparison (left, precision@10). Timbre is the strongest handcrafted group alone in the separate 1,500-song study (right, precision@7). The panels use independently sampled galleries and different neighbour counts; see report Sections 5.1–5.2.

## Licences and attribution

FMA metadata is released under **CC BY 4.0**. Recordings carry track-specific licences, which are retained with attribution in the manifest. Audio, model weights and generated caches stay outside Git. See the [official FMA source and terms](https://github.com/mdeff/fma) and [dataset attribution notes](docs/FMA_DOWNLOAD.md).

## AI use disclosure

| Tool                                      | How it was used                                                                                                                  | What was checked or modified                                                                                        |
| ----------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. Also helped with README edits to ensure no missed deliverables. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
