# Tejas Rao — Foundation models and shared application

This is **Tejas Rao’s individual contribution guide** for the Option B Sound Atlas project. My lead area is foundation models, vector navigation and text-guided steering. The combined report was approved in class; individual guides distinguish each collaborator’s implementation and analysis. Collaborators: Aryan Grang and Vedant Kollare.

| Submission | Link |
| --- | --- |
| Project, code and all setup instructions | [Main README](README.md) |
| Approved combined report | [Report PDF](docs/report/sound_atlas_report.pdf) |
| Approximately three-minute showcase | [Tejas’s video](https://youtu.be/rL9g-vyjHyU) |

CLAP and MERT represent recordings as fixed-length vectors. The shared controller handles ID alignment, retrieval, filtering, layout and playback across all methods.

| Model | Input and pooling | Vector | Retrieval |
| --- | --- | ---: | --- |
| CLAP | 48 kHz mono audio; 10-second windows pooled by valid duration; aligned text encoder | 512, L2-normalized | Cosine, descending |
| MERT | 24 kHz mono audio; last-layer frame means pooled across windows by valid duration | 768, L2-normalized | Cosine, descending |

Checkpoints and revisions are pinned in `music_genome/settings.py`. Library queries reuse cached vectors and exclude themselves. Uploads use the same encoder and preprocessing. CLAP descriptions enter its aligned text branch. MERT supports audio queries.

## Individual contribution and collaboration

I led the CLAP/MERT representation family, including preprocessing, duration-weighted pooling, normalized feature caches and audio/text retrieval. I developed vector interpolation, nearest-unused-song routes and CLAP text-guided steering, and integrated the representation families into the shared application, Atlas and audio-free SQLite workflow.

With Aryan, I worked on dataset preparation, artist-aware evaluation design, descriptor weighting, ablation and genre-retrieval interpretation. With Vedant, I worked on spectrogram descriptor extensions, query integration, ranking agreement and representation-combination experiments. My additions included pooled-pixel/PCA descriptors and the later shared 250-song edit study, which is distinct from Vedant's original 200-song study.

All three authors contributed to project selection, research questions and scope, shared interface design, cross-representation review, report discussion, figure review and showcase planning. Aryan led handcrafted descriptors and Vedant led the original spectrogram representation. These responsibilities follow the contribution table in Section 6.2 of the [report](docs/report/sound_atlas_report.pdf); shared work includes experimental design and interpretation alongside implementation.

## Setup and reproduction

The [main README's collapsible setup](README.md#setup-and-dataset) contains Python 3.12 environment creation, dataset and SQLite downloads, commands for all three feature families, and native Python/Gradio/Streamlit launch instructions. The full audio route acquires the pinned model weights with the direct `extract_features.py` commands; the FMA runner subsequently uses local weights. Feature caches carry track IDs, configuration and the manifest fingerprint. See [foundation-analysis reproduction](docs/FOUNDATION_ANALYSIS.md) for the experiments.

## Analysis and interpretation

![Foundation-model query and results](docs/images/foundation_models_query_report.png)

**Similarity paths** offers normalized interpolation, nearest-unused-song bridges, random controls and CLAP text-direction steering. Foundation analysis includes an artist-disjoint linear genre probe and CLAP prompt correspondence. Stability compares the same edited songs across representations.

Cosines are model-specific. MERT's shared embedding direction gives high different-song cosines, so scores require within-space interpretation. Genre labels measure coarse musical categories. The [audio-free SQLite setup](docs/REPRESENTATION_BUNDLE.md) supports cached library/prompt queries, vector labs and analysis.

## Dataset and shared exploration

All three applications use the same catalogue, cached features and retrieval logic. Select a song to inspect its metadata and retrieve neighbours. Compare original, random and similarity ordering with raster, Hilbert, zigzag or spiral placement.

The dataset is the official **FMA Small** release (`fma_small.zip` plus `fma_metadata.zip`) from the [FMA project](https://github.com/mdeff/fma): 8,000 originals, 7,988 playable songs, and 7,987 common spectrogram-covered IDs. [Download checksums, preprocessing and exclusions](docs/FMA_DOWNLOAD.md) identify the subset. Metadata is CC BY 4.0; audio has track-specific licences. Audio, weights and caches stay outside Git.

## Observations and learning

- **What did I discover?** CLAP retrieves same-genre neighbours more often than MERT in the reported comparisons; the artist-held-out probe reaches 68.6% versus 55.7% balanced accuracy on its fixed split.
- **What changed with another representation?** CLAP supports description queries; MERT supports audio queries. Their neighbourhoods and Atlas projections differ even for the same collection.
- **What surprised me?** MERT’s high cosine between different recordings does not imply stronger genre retrieval. Scores need a representation-specific baseline.
- **What did I learn?** Vector interpolation defines retrieval targets, but neither a smooth 2D map nor high target-fit cosine establishes perceptually smooth listening transitions. More artist splits and listening studies would strengthen the conclusions.

CLAP leads the common genre-retrieval comparison. The [combined report](docs/report/sound_atlas_report.pdf) defines sample scopes, metrics and limitations.

![Four-song CLAP route from Food to Roy: guided songs fit the intermediate vector targets more closely than seed-42 random songs](docs/images/navigation_findings.png)

The guided route fits the intermediate targets more closely than the seed-42 random route with the same endpoints. That follows from selecting songs by target cosine; it does not establish smoother listening transitions. This is the four-song example in report Figure 3.

## AI use disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
