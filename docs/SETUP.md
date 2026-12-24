# Setup and run

Run every command from the repository root. A clean Python 3.12.13 virtual-environment installation was verified on macOS Apple Silicon on 24 December 2026, including the full test suite and all three applications. See [verification results and scope](INSTALL_VERIFICATION.md). CPU is the portable extraction default. Building all representations and maps takes substantial time and storage.

## Create the environment

Install Python 3.12, then:

```bash
git clone https://github.com/tejas-n-rao/visualai_MusicExplorer.git
cd visualai_MusicExplorer
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

The commands below use POSIX/macOS paths. On Windows, activate with `.venv\Scripts\Activate.ps1` and use `python` in place of `.venv/bin/python`.

[requirements.txt](../requirements.txt) declares runtime dependencies. [requirements-lock.txt](../requirements-lock.txt) records the development machine's installed package snapshot; use `python -m pip install -r requirements-lock.txt -r requirements.txt` to request that snapshot while retaining required extras. It is not a cross-platform lock. Python's native server does not depend on Gradio or Streamlit at runtime, but uses the same data/feature packages.

## Download and prepare FMA Small

```bash
.venv/bin/python scripts/download_fma.py
.venv/bin/python prepare_fma.py
```

The downloader resumes interrupted work and verifies the official audio/metadata archives. Allow about 18 GB for downloading, assembly and extraction, plus space for features and model weights. Preserve original recordings and track-specific licences. Do not upload audio or model caches to Git. See [source, subset identity, checksums, preprocessing and exclusions](FMA_DOWNLOAD.md).

Preparation creates the playable manifest, full inventory and exclusion report under ignored `data/fma_small/`. It does **not** create representation caches. The recorded local coverage is 7,988 playable tracks from 8,000 originals, with 7,987 spectrogram tracks. Decoder differences can affect coverage; compare the saved IDs and preparation report.

## Build feature caches

A fresh clone needs this step before the default STFT/PCA query view is usable. All three applications share the resulting caches; switching Git branches does not provide those caches.

```bash
# Online first extraction: acquire pinned checkpoints and build foundation vectors.
.venv/bin/python extract_features.py --model CLAP
.venv/bin/python extract_features.py --model MERT

# Build measured audio descriptors.
.venv/bin/python scripts/handcrafted.py extract --workers 4
.venv/bin/python scripts/handcrafted.py validate

# Build all twelve STFT/Mel/CQT × HOG/LBP/pixels/PCA spaces.
.venv/bin/python scripts/fma.py spectro-extract --workers 4
.venv/bin/python scripts/fma.py spectro-validate
```

The direct `extract_features.py` commands permit first-time model downloads. The `scripts/fma.py` runner sets `HF_HUB_OFFLINE=1`; its `extract`, app upload and arbitrary CLAP text operations therefore require the pinned checkpoints already downloaded. If an inherited `HF_HUB_OFFLINE=1` is set in your terminal, unset it before first online extraction. Checkpoints are pinned in [settings.py](../music_genome/settings.py) and stored under ignored `cache/huggingface/`. Extraction resumes saved work. Use `--rebuild` only when recomputation is intended.

The spectrogram command includes pooled pixels and corpus-fitted PCA by default; no separate feature-only pass is required on a fresh setup. For existing image caches, see the [spectrogram guide](SPECTROGRAM.md).

For the Streamlit Atlas, prepare UMAP and t-SNE coordinates after all features exist:

```bash
.venv/bin/python scripts/prepare_atlas.py
```

Saved analysis results in [music_genome/analysis](../music_genome/analysis/) support the report's measurements. Additional analysis preparation is documented in [foundation analysis](FOUNDATION_ANALYSIS.md), [stability](STABILITY.md) and [agreement/fusion](META_ANALYSIS.md).

## Launch the applications

Run one command per terminal, from the repository root:

| Application | Command | Local URL |
| --- | --- | --- |
| Streamlit (main) | `.venv/bin/python scripts/fma.py serve` | http://127.0.0.1:8502 |
| Gradio | `.venv/bin/python scripts/fma.py gradio` | http://127.0.0.1:7860 |
| Native Python | `.venv/bin/python scripts/fma.py native` | http://127.0.0.1:8000 |

Open the printed URL. Native Python serves a local HTML/JavaScript interface through Python's standard-library HTTP server. If port 8000 is occupied, add `--port 8001`. Gradio may choose another port if 7860 is occupied; use the printed address. Stop each app with **Ctrl+C** in its terminal.

All three support library queries, uploads, CLAP descriptions, metadata filtering, ordering/traversal comparisons and CSV/PNG exports. Streamlit additionally exposes dataset EDA, Atlas, similarity paths and the full analysis workspace. Existing library queries reuse cached vectors; uploads and new CLAP descriptions require their relevant extractor/model. Raw cosine and handcrafted distance scores have different meanings and cannot be compared as probabilities.

## Optional: explore without recordings

[Download `music_genome.sqlite` from Google Drive](https://drive.google.com/file/d/1ewbFT9HP0wD7SZvrsFna2a6I4DCMAoJR/view?usp=sharing). Keep it outside Git, for example at `cache/exports/music_genome.sqlite`. Then run:

```bash
.venv/bin/python scripts/representations.py serve --database cache/exports/music_genome.sqlite
```

The 1.87 GB database restores about 2.15 GB of caches. Streamlit supports library/saved-description queries and prepared views, with playback and uploads disabled. See [bundle contents and sharing instructions](REPRESENTATION_BUNDLE.md). The full download-and-extract workflow above does not require this bundle. Prepared Atlas coordinates carry exact NumPy/scikit-learn/UMAP versions: install the original snapshot with `.venv/bin/python -m pip install -r requirements-lock.txt -r requirements.txt` to reuse those saved maps, or compute compatible maps locally from the bundled vectors. The clean-install check verified the current `requirements.txt` resolution; it did not reinstall every older snapshot version.

## Validation

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m pip check
.venv/bin/python scripts/handcrafted.py validate
.venv/bin/python scripts/fma.py spectro-validate
.venv/bin/python scripts/fma.py validate --models CLAP MERT
```

With native and Gradio running on their default ports, compare rankings across all 15 spaces and check handcrafted weight/range exports:

```bash
.venv/bin/python scripts/check_simple_interfaces.py
```

Optional development dependencies are in [requirements-dev.txt](../requirements-dev.txt). See [validation scope](VALIDATION.md) for interpretation; some historical browser scripts still expect older UI tabs.
