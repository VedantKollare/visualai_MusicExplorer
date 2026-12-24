# Sound Atlas

We chose **Option B — Complex or interdisciplinary datasets**: a more ambitious audio-as-images project that turns recordings into spectrograms and compares them with handcrafted measurements and CLAP/MERT embeddings. Streamlit is the main application; Gradio and native Python provide the same essential library, audio and CLAP text queries across all 15 representation spaces.

![Streamlit spectrogram query and nearest neighbours](docs/images/spectrogram_query.gif)

## Submission deliverables

| Deliverable | Submission / links | Status |
| --- | --- | --- |
| 1. GitHub code repository | [Source code](https://github.com/tejas-n-rao/visualai_MusicExplorer), [setup and run instructions](docs/SETUP.md), [dependencies](requirements.txt), [package snapshot](requirements-lock.txt), [project visuals](docs/images/), [dataset, preprocessing and attribution](docs/FMA_DOWNLOAD.md) | Source and documentation available; local changes must be committed and pushed before submission. |
| 2. Native Python implementation | [Python HTTP server](app_native.py), [browser interface](native_ui.html), [launch instructions](docs/SETUP.md#launch-the-applications) | Uses the shared Python virtual environment and feature caches. |
| 3. Gradio application | [Application](app_gradio.py), [launch instructions](docs/SETUP.md#launch-the-applications) | Core queries, representation inspection, filters, layouts and exports. |
| 4. Streamlit application | [Application](app_streamlit.py), [launch instructions](docs/SETUP.md#launch-the-applications) | Main explorer, dataset EDA, Atlas, similarity paths and analysis. |
| 5. Visual Data Exploration Report | [Combined report PDF](docs/report/sound_atlas_report.pdf) · [Aryan’s individual report](reports/Aryan_Report_Handcrafted.pdf) · [Vedant’s individual report](reports/Vedant_Report_Spectrograms.pdf) | The combined report was approved in class. Individual READMEs describe each person’s contribution. |
| 6. Three-minute showcase / pitch | [Aryan](https://www.youtube.com/watch?v=Dbupl_sIT44) · [Vedant](https://www.youtube.com/watch?v=mokrkRqBGIs) · [Tejas](https://youtu.be/rL9g-vyjHyU) | Three individual showcase videos linked by presenter; the same links appear in the report. |

We received approval in class to submit a combined report. The individual READMEs below describe each person’s contributions. The final combined report PDF is included under `docs/report/`. The report contains the methods, experiments, findings, limitations and learning outcomes.

## Setup and dataset

Follow [complete setup instructions](docs/SETUP.md) for a fresh clone, dataset preparation, feature extraction and launching all three applications. For the optional audio-free SQLite workflow, see [representation bundle instructions](docs/REPRESENTATION_BUNDLE.md); [download the shared SQLite bundle](https://drive.google.com/file/d/1ewbFT9HP0wD7SZvrsFna2a6I4DCMAoJR/view?usp=sharing).

We use the official **FMA Small** release: `fma_small.zip` and `fma_metadata.zip` from the [FMA project](https://github.com/mdeff/fma). The 8,000 downloaded originals yield a local playable catalogue of 7,988 tracks; spectrogram features cover 7,987. [Archive checksums, exclusions, preprocessing and download commands](docs/FMA_DOWNLOAD.md) identify the exact release and preparation. Audio, model weights and generated caches are excluded from Git. Metadata is CC BY 4.0; recordings retain their track-specific licences and attribution.

## Collaborators

| Contributor | Lead representation family | Guide |
| --- | --- | --- |
| Tejas Rao | Foundation models: CLAP and MERT | [Tejas README](README_TEJAS.md) |
| Aryan Grang | Handcrafted audio descriptors | [Aryan README](README_ARYAN.md) |
| Vedant Kollare | Spectrogram transforms and image descriptors | [Vedant README](README_VEDANT.md) |

See [file contributions](CONTRIBUTIONS.md) for implementation attribution; the report also describes shared planning, experimental design and review.

## Representations and exploration

| Family | Visual representation and comparison | Guide |
| --- | --- | --- |
| Foundation models | CLAP/MERT vectors; metadata tiles; cosine similarity | [Tejas](README_TEJAS.md) |
| Handcrafted audio | 115 measured descriptors; query/result fingerprints; calibrated weighted group distance | [Aryan](README_ARYAN.md) |
| Spectrograms | STFT/Mel/CQT pictures with HOG/LBP/pixels/PCA; CSLS-adjusted ordering with raw cosine displayed | [Vedant](README_VEDANT.md) |

Original, seeded random and similarity orderings share raster, Hilbert, zigzag and spiral grid traversals. Select a song, inspect its metadata or representation, and retrieve neighbours; changing traversal preserves the ranking.

Open **Analysis → Do representations complement each other?** for the [100-query Spearman study](docs/SONG_CORRELATION.md), with tabs for all methods, spectrogram methods and handcrafted ablations.

The report compares same-genre retrieval across representations and examines descriptor-group contributions. See the [combined report](docs/report/sound_atlas_report.pdf) for methods and limits.

## AI use disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
