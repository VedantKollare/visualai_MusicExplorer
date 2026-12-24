# Aryan Grang — Handcrafted musical descriptors

This is **Aryan Grang’s individual contribution guide** for the Option B Sound Atlas project. My lead area is handcrafted descriptors, calibrated distance and fingerprints. The combined report was approved in class; individual guides distinguish each collaborator’s implementation and analysis. [Main submission README](README.md) · [Contribution map](CONTRIBUTIONS.md). Collaborators: Tejas Rao, Vedant Kollare. Shared work included project planning, interface review, experimental interpretation and report discussion; the file tables below identify implementation responsibilities.

- **Student:** Aryan Grang · DATA434/COMP434 Visual AI, Krea University · Mini Project, December 2026
- **Showcase video (about 3 min):** https://youtu.be/Dbupl_sIT44
- **Report:** [Visual Data Exploration Report (PDF)](reports/Aryan_Report_Handcrafted.pdf)

## Individual AI and collaboration disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Claude (Anthropic) | Brainstorming the project idea, making a structured plan, and helping create the user interface. | Ran the Streamlit and Gradio apps on the full 7,988-song database and checked every reported number against the app's own analysis output. |

- **Collaborators:** Tejas and Vedant (teammates on Sound Atlas).
- **Nature of collaboration:** shared dataset preparation, the shared app and grid, and a common evaluation protocol. Tejas built the foundation-model embeddings (CLAP, MERT) and the shared app; Vedant built the spectrogram representations and the stability and meta-analysis studies.
- **My individual contribution:** the 115-descriptor handcrafted representation (extraction, preprocessing, calibrated weighted distance), its interface controls (fingerprints, matching weights, attribute ranges), the comparison of all fifteen representations, and the descriptor ablation.

## Method

Each recording becomes 115 measured audio descriptors. Six independently weighted groups make retrieval interpretable.

| Group | Measurements | Dimensions |
| --- | --- | ---: |
| Rhythm | Tempo, onset density/strength, tempogram summaries | 12 |
| Harmony | Chroma and Tonnetz means/variation | 36 |
| Timbre | MFCCs and spectral shape | 46 |
| Dynamics | RMS level/variation and dB range | 3 |
| Texture | Spectral contrast and zero-crossing rate | 16 |
| Repetition | Lagged chroma-similarity summaries | 2 |

Extraction uses the first up to 30 seconds, mono at 22.05 kHz. Unavailable estimates remain NaN in the raw table. Reference preprocessing median-imputes missing values, applies declared log transforms, and standardizes each column. Uploads reuse these frozen parameters.

For group g, distance is the RMS difference of standardized features divided by the stored group calibration scale. The final distance averages these values with nonnegative weights normalized to sum to one. Smaller values rank first. Raw attribute filters constrain eligible recordings before retrieval.

![Handcrafted query and results](docs/images/handcrafted_query_report.png)

## Representation and files

`cache/fma_small/handcrafted_v1/` stores `features_raw.npy`, standardized `features.npy`, `missing_mask.npy`, stable `track_ids.json`, feature/group definitions, extractor configuration and frozen `preprocessing.json`. Rows cover 7,988 usable recordings.

| Files | Purpose |
| --- | --- |
| `music_genome/handcrafted.py` | Descriptor extraction, frozen preprocessing, weighting and filtering |
| `music_genome/ui/handcrafted.py` | Library/upload queries, group weights, raw ranges and fingerprints |
| `music_genome/ui/handcrafted_representation.py`, `handcrafted_visuals.py` | Expandable method explanation, interactive 115-cell query/result fingerprints and group contributions |
| `music_genome/analysis/handcrafted/` | Single-group retrieval, ablation and genre distributions |
| `music_genome/analysis/comparison/` | Shared-ID representation comparison |
| `scripts/handcrafted.py`, `tests/test_handcrafted*.py` | Extraction, validation and regression checks |

The base descriptor method and ablation are Aryan's. Tejas added shared full-catalog/UI integration and query fingerprints. All methods reuse the common manifest, ordering, traversal and playback adapters. See [attribution](CONTRIBUTIONS.md).

## Reproduce

Complete the [environment, dataset and shared cache setup](docs/SETUP.md) first; then run from the repository root:

```bash
.venv/bin/python scripts/handcrafted.py extract --workers 4
.venv/bin/python scripts/handcrafted.py validate
.venv/bin/python scripts/fma.py serve
```

Open **Querying / Exploring → Handcrafted**. Open **How the handcrafted representation works** for the descriptor groups, frozen preprocessing and distance equation. Query/result fingerprints use six interactive bands: hover shows the descriptor, raw units, actual standardized value and imputation status. Colours clip to ±3 for display; retrieval uses the full standardized values. Weighted distances retain their own units.

The [downloadable SQLite bundle](https://drive.google.com/file/d/1ewbFT9HP0wD7SZvrsFna2a6I4DCMAoJR/view?usp=sharing) ([contents](docs/REPRESENTATION_BUNDLE.md)) contains the complete handcrafted cache. Library queries, fingerprints, Atlas and analysis work without recordings. For comparisons with spectrograms, align the common 7,987 IDs and account for missing `fma_072059`. Handcrafted Atlas uses Euclidean distance; search uses calibrated weighted group distance.

## Submission and applications

| Deliverable | Entry point / submission link |
| --- | --- |
| Code, dataset and dependencies | [Source repository](https://github.com/tejas-n-rao/visualai_MusicExplorer), [setup/venv/download instructions](docs/SETUP.md), [requirements](requirements.txt), [dataset provenance and licence notes](docs/FMA_DOWNLOAD.md) |
| Native Python | `.venv/bin/python scripts/fma.py native` → http://127.0.0.1:8000 · [source](app_native.py) |
| Gradio | `.venv/bin/python scripts/fma.py gradio` → http://127.0.0.1:7860 · [source](app_gradio.py) |
| Streamlit | `.venv/bin/python scripts/fma.py serve` → http://127.0.0.1:8502 · [source](app_streamlit.py) |
| Reports | [Aryan’s individual report](reports/Aryan_Report_Handcrafted.pdf) · [Approved combined report](docs/report/sound_atlas_report.pdf) |
| Approximately three-minute showcase | [Aryan’s showcase video](https://www.youtube.com/watch?v=Dbupl_sIT44) |

Use Python 3.12 in the shared virtual environment. All three applications use the same catalogue, cached features and retrieval logic. Select a song to inspect its metadata and retrieve neighbours. Compare original, random and similarity ordering with raster, Hilbert, zigzag or spiral placement. Stop a server with Ctrl+C.

The dataset is the official **FMA Small** release (`fma_small.zip` plus `fma_metadata.zip`) from the [FMA project](https://github.com/mdeff/fma): 8,000 originals, 7,988 playable songs, and 7,987 common spectrogram-covered IDs. [Download checksums, preprocessing and exclusions](docs/FMA_DOWNLOAD.md) identify the subset. Metadata is CC BY 4.0; audio has track-specific licences. Audio, weights and caches stay outside Git.

## Observations and learning

- **What did I discover?** On the separate 1,500-song precision@7 study, timbre is strongest alone (32.3%), while removing rhythm gives the largest loss from the full combination (2.91 percentage points).
- **What changed with another method?** Group weights and leave-one-group-out ablations change rankings while the query/result fingerprints keep the underlying measured differences inspectable.
- **What surprised me?** Removing repetition raises genre precision by 1.02 points in that study. Adding another measured feature group need not improve retrieval.
- **What did I learn?** Different units need frozen scaling and group calibration. An ablation’s ranking correlation measures sensitivity; its genre-precision change measures a different outcome. Genre labels and one sampled gallery limit generalization.

Descriptor-group results show that a group’s performance alone differs from its contribution to the full combination. The common representation comparison and group study use different protocols, as labelled. See the [combined report](docs/report/sound_atlas_report.pdf) for methods and limits.

## Shared application AI assistance

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
