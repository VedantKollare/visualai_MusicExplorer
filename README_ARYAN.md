# Aryan Grang — Handcrafted musical descriptors

This is **Aryan Grang’s individual contribution guide** for the Option B Sound Atlas project. My lead area is handcrafted descriptors, calibrated distance and fingerprints. The combined report was approved in class; individual guides distinguish each collaborator’s implementation and analysis. [Main submission README and setup](README.md). Collaborators: Tejas Rao and Vedant Kollare.

- **Student:** Aryan Grang · DATA434/COMP434 Visual AI, Krea University · Mini Project, December 2026
- **Showcase video (about 3 min):** https://youtu.be/Dbupl_sIT44
- **Report:** [Approved combined report (PDF)](docs/report/sound_atlas_report.pdf)

## Individual AI and collaboration disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Claude (Anthropic) | Brainstorming the project idea, making a structured plan, and helping create the user interface. | Ran the Streamlit and Gradio apps on the full 7,988-song database and checked every reported number against the app's own analysis output. |

- **Collaborators:** Tejas and Vedant (teammates on Sound Atlas).
- **Nature of collaboration:** shared dataset preparation, the shared app and grid, and a common evaluation protocol. Tejas led foundation-model embeddings (CLAP, MERT) and shared app integration; Vedant led spectrogram representations and their original edit-stability and meta-analysis studies. The later shared 250-song edit study is distinct from Vedant's original 200-song study.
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

## Individual contribution and collaboration

I led the 115-descriptor representation, including acoustic feature selection, missing-value handling, frozen preprocessing and calibrated weighted group distance. My exploration focuses on explaining a match through the six descriptor groups, query/result fingerprints, adjustable weights and raw attribute ranges. The representation covers all 7,988 playable recordings.

With Tejas, I worked on descriptor weighting, ablation, genre-retrieval interpretation, dataset preparation and artist-aware evaluation design. With Vedant, I compared acoustic measurements with spectrogram patterns and interpreted edit-stability results. Tejas contributed full-catalogue integration and interactive query fingerprints to the shared interface.

All three authors contributed to project selection, research questions and scope, shared interface design, cross-representation review, report discussion, figure review and showcase planning. These responsibilities follow Section 6.2 of the [report](docs/report/sound_atlas_report.pdf), including experimental design and interpretation alongside implementation.

## Reproduce

Use the [main README's collapsible setup](README.md#setup-and-dataset) for Python 3.12, dataset or SQLite downloads, handcrafted extraction/validation and all three application launch commands. The shared guide also includes CLAP/MERT and spectrogram caches for cross-method comparisons.

Open **Querying / Exploring → Handcrafted**. Open **How the handcrafted representation works** for the descriptor groups, frozen preprocessing and distance equation. Query/result fingerprints use six interactive bands: hover shows the descriptor, raw units, actual standardized value and imputation status. Colours clip to ±3 for display; retrieval uses the full standardized values. Weighted distances retain their own units.

The [SQLite route](README.md#setup-and-dataset) contains the complete handcrafted cache. Library queries, fingerprints, Atlas and analysis work without recordings. For comparisons with spectrograms, align the common 7,987 IDs and account for missing `fma_072059`. Handcrafted Atlas uses Euclidean distance; search uses calibrated weighted group distance.

## Dataset and shared exploration

All three applications use the same catalogue, cached features and retrieval logic. Select a song to inspect its metadata and retrieve neighbours. Compare original, random and similarity ordering with raster, Hilbert, zigzag or spiral placement.

The dataset is the official **FMA Small** release (`fma_small.zip` plus `fma_metadata.zip`) from the [FMA project](https://github.com/mdeff/fma): 8,000 originals, 7,988 playable songs, and 7,987 common spectrogram-covered IDs. [Download checksums, preprocessing and exclusions](docs/FMA_DOWNLOAD.md) identify the subset. Metadata is CC BY 4.0; audio has track-specific licences. Audio, weights and caches stay outside Git.

## Observations and learning

- **What did I discover?** On the separate 1,500-song precision@7 study, timbre is strongest alone (32.3%), while removing rhythm gives the largest loss from the full combination (2.91 percentage points).
- **What changed with another method?** Group weights and leave-one-group-out ablations change rankings while the query/result fingerprints keep the underlying measured differences inspectable.
- **What surprised me?** Removing repetition raises genre precision by 1.02 points in that study. Adding another measured feature group need not improve retrieval.
- **What did I learn?** Different units need frozen scaling and group calibration. An ablation’s ranking correlation measures sensitivity; its genre-precision change measures a different outcome. Genre labels and one sampled gallery limit generalization.

Descriptor-group results show that a group’s performance alone differs from its contribution to the full combination. The common representation comparison and group study use different protocols, as labelled. See the [combined report](docs/report/sound_atlas_report.pdf) for methods and limits.

![Common representation comparison and handcrafted groups: timbre is strongest alone, while all six groups achieve 34.3 percent precision at seven](docs/images/genre_findings.png)

The right panel compares each descriptor group alone with all six together (34.3% precision@7). Timbre reaches 32.3% alone, but the separate ablation finds rhythm contributes most to the combination. The left panel uses a different 1,500-song gallery and precision@10; see report Sections 5.1–5.2.

## Shared application AI assistance

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
