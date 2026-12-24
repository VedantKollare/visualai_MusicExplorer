# Tejas Rao — Foundation models and shared application

This is **Tejas Rao’s individual contribution guide** for the Option B Sound Atlas project. My lead area is foundation models, vector navigation and text-guided steering. The combined report was approved in class; individual guides distinguish each collaborator’s implementation and analysis. [Main submission README](README.md) · [Contribution map](CONTRIBUTIONS.md). Collaborators: Aryan Grang, Vedant Kollare. Shared work included project planning, interface review, experimental interpretation and report discussion; the file tables below identify implementation responsibilities.

CLAP and MERT represent recordings as fixed-length vectors. The shared controller handles ID alignment, retrieval, filtering, layout and playback across all methods.

| Model | Input and pooling | Vector | Retrieval |
| --- | --- | ---: | --- |
| CLAP | 48 kHz mono audio; 10-second windows pooled by valid duration; aligned text encoder | 512, L2-normalized | Cosine, descending |
| MERT | 24 kHz mono audio; last-layer frame means pooled across windows by valid duration | 768, L2-normalized | Cosine, descending |

Checkpoints and revisions are pinned in `music_genome/settings.py`. Library queries reuse cached vectors and exclude themselves. Uploads use the same encoder and preprocessing. CLAP descriptions enter its aligned text branch. MERT supports audio queries.

## Files and responsibilities

| Files | Purpose |
| --- | --- |
| `encoders.py`, `features.py`, `extract_features.py` | Model adapters, resumable extraction and provenance checks |
| `dataset.py`, `audio.py`, `downloads.py`, `fma.py` | Manifest, excerpt decoding and verified corpus preparation |
| `explorer.py`, `similarity.py`, `grid.py`, `exports.py` | Shared retrieval, filters, order/traversal and exports |
| `playback.py`, `tile_player.py`, `tile_player_assets/` | Query previews and one browser playback controller |
| `atlas_sources.py`, `projections.py`, `ui/atlas.py` | Cached UMAP/t-SNE projections of every registered representation |
| `analysis/foundation/`, `analysis/stability/`, `portable/` | Foundation analyses, randomized-edit study and SQLite distribution |
| `app_streamlit.py`, `ui/eda.py`, shared UI adapters | Application shell, analysis navigation and integration |

Module paths are relative to `music_genome/` except root scripts. Aryan owns the handcrafted method; Vedant owns the original spectrogram method. Shared additions include query fingerprints, direct pixels/PCA, UI integration and the fixed-team fusion extension. See [full attribution](CONTRIBUTIONS.md).

## Reproduce

After [environment and dataset setup](docs/SETUP.md), run from the repository:

```bash
.venv/bin/python extract_features.py --model CLAP
.venv/bin/python extract_features.py --model MERT
.venv/bin/python scripts/fma.py validate --models CLAP MERT
.venv/bin/python scripts/fma.py serve
```

First-time weight acquisition uses `extract_features.py --model CLAP` or `--model MERT` with network access. The FMA runner otherwise uses local weights. Feature NPZ files carry track IDs, model configuration and the manifest fingerprint.

## Analysis and interpretation

![Foundation-model query and results](docs/images/foundation_models_query_report.png)

**Similarity paths** offers normalized interpolation, nearest-unused-song bridges, random controls and CLAP text-direction steering. Foundation analysis includes an artist-disjoint linear genre probe and CLAP prompt correspondence. Stability compares the same edited songs across representations.

Cosines are model-specific. MERT's shared embedding direction gives high different-song cosines, so scores require within-space interpretation. Genre labels measure coarse musical categories. The [audio-free SQLite setup](docs/REPRESENTATION_BUNDLE.md) supports cached library/prompt queries, vector labs and analysis.

## Submission and applications

| Deliverable | Entry point / submission link |
| --- | --- |
| Code, dataset and dependencies | [Source repository](https://github.com/tejas-n-rao/visualai_MusicExplorer), [setup/venv/download instructions](docs/SETUP.md), [requirements](requirements.txt), [dataset provenance and licence notes](docs/FMA_DOWNLOAD.md) |
| Native Python | `.venv/bin/python scripts/fma.py native` → http://127.0.0.1:8000 · [source](app_native.py) |
| Gradio | `.venv/bin/python scripts/fma.py gradio` → http://127.0.0.1:7860 · [source](app_gradio.py) |
| Streamlit | `.venv/bin/python scripts/fma.py serve` → http://127.0.0.1:8502 · [source](app_streamlit.py) |
| Approved combined report | [Combined report PDF](docs/report/sound_atlas_report.pdf) |
| Approximately three-minute showcase | [Tejas’s showcase video](https://youtu.be/rL9g-vyjHyU) |

Use Python 3.12 in the shared virtual environment. All three applications use the same catalogue, cached features and retrieval logic. Select a song to inspect its metadata and retrieve neighbours. Compare original, random and similarity ordering with raster, Hilbert, zigzag or spiral placement. Stop a server with Ctrl+C.

The dataset is the official **FMA Small** release (`fma_small.zip` plus `fma_metadata.zip`) from the [FMA project](https://github.com/mdeff/fma): 8,000 originals, 7,988 playable songs, and 7,987 common spectrogram-covered IDs. [Download checksums, preprocessing and exclusions](docs/FMA_DOWNLOAD.md) identify the subset. Metadata is CC BY 4.0; audio has track-specific licences. Audio, weights and caches stay outside Git.

## Observations and learning

- **What did I discover?** CLAP retrieves same-genre neighbours more often than MERT in the reported comparisons; the artist-held-out probe reaches 68.6% versus 55.7% balanced accuracy on its fixed split.
- **What changed with another representation?** CLAP supports description queries; MERT supports audio queries. Their neighbourhoods and Atlas projections differ even for the same collection.
- **What surprised me?** MERT’s high cosine between different recordings does not imply stronger genre retrieval. Scores need a representation-specific baseline.
- **What did I learn?** Vector interpolation defines retrieval targets, but neither a smooth 2D map nor high target-fit cosine establishes perceptually smooth listening transitions. More artist splits and listening studies would strengthen the conclusions.

CLAP leads the common genre-retrieval comparison. The separate handcrafted experiment is shown in the second panel; sample scopes and metrics are defined in the report. See the [combined report](docs/report/sound_atlas_report.pdf) for methods and limits.

## AI use disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
