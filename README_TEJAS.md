# Tejas Rao — Foundation models and shared application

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

After [setup](README.md), run from the repository:

```bash
.venv/bin/python scripts/fma.py extract --model CLAP
.venv/bin/python scripts/fma.py extract --model MERT
.venv/bin/python scripts/fma.py validate --models CLAP MERT
.venv/bin/python scripts/fma.py serve
```

First-time weight acquisition uses `extract_features.py --model CLAP` or `--model MERT` with network access. The FMA runner otherwise uses local weights. Feature NPZ files carry track IDs, model configuration and the manifest fingerprint.

## Analysis and interpretation

**Analysis → Foundation models → CLAP/MERT → Vector navigation** offers normalized interpolation, nearest-unused-song bridges, random controls and CLAP text-direction steering. Foundation analysis includes an artist-disjoint linear genre probe and CLAP prompt correspondence. Stability compares the same edited songs across representations.

Cosines are model-specific. MERT's shared embedding direction gives high different-song cosines, so scores require within-space interpretation. Genre labels measure coarse musical categories. The [audio-free SQLite setup](docs/REPRESENTATION_BUNDLE.md) supports cached library/prompt queries, vector labs and analysis.
