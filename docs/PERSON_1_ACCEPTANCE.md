> Historical acceptance checkpoint. This document records an earlier project stage; its placeholder, subtab and pending-work statements are superseded by the integrated implementation. For current status use [validation](VALIDATION.md), [interface](INTERFACES.md), [setup](SETUP.md) and [individual guide](../README_TEJAS.md).

# Revised Tejas acceptance audit

This checklist tracks the revised specification against executable evidence. Pending items are not claims of completion. All 8,000 FMA Small originals are downloaded and checksum-verified; preparation produced 7,988 usable tracks and an inventory recording all 12 exclusions. Both full model caches are built and real-data validation passed. The earlier FMA pilot remains separate.

| Requirement | Work / evidence to complete |
| --- | --- |
| Corpus scale and provenance | All 8,000 originals downloaded with verified published archive checksums and per-member CRCs; 7,988 usable tracks; five missing licences, six decoder failures and one silent excerpt retained in the complete inventory |
| Canonical audio | FMA Small keeps its supplied 30-second MP3s and original channels/rate; configurable silence threshold remains pending |
| Resumable preparation | Resume downloads and preparation without redownloading completed shards; bounded storage; no raw source overwrite |
| Versioned representations | Separate MERT/CLAP stores with IDs, exact preprocessing, dependency versions, metric/direction and manifest fingerprints |
| Resumable extraction | Per-track identity/config checkpoints, explicit rebuild, atomic complete stores and failure JSONL implemented; recovery tested; both 7,988-track stores built without failures |
| Encoders | Real pinned MERT/CLAP share corpus/upload adapters. CPU/MPS and equal-length window batching tested against real pilot vectors; smallest cosine agreement exceeded 0.9999999 |
| Retrieval | Filter candidates before ranking; deterministic ID ties; K=20 default, up to 200; reference excluded; reject invalid vectors |
| Query state | Per-session mutable query state; shared immutable catalog/features/model resources; local-only model loading in apps |
| Uploads | Validated format, size and duration; cleanup; uploads stay outside the reference corpus |
| Grids | Shared ordering and placement; square raster/Hilbert pages with blank cells; preserve query, ranks, filters and selection |
| Playback | Explicit tile playback controls; correct ID after filtering, shuffling and paging; stop prior audio on selection changes |
| UI details | Cache coverage/status, checkpoint/dimension, query source, raw score/rank and filters; recoverable errors |
| Reproducible exports | Query configuration, representation, corpus fingerprint, IDs, ranks and scores |
| Execution formats | Native Python, Gradio and Streamlit parity; document host-specific native GUI limitations |
| Documentation | Actual commands, resource measurements, screenshots, attribution, AI/collaboration disclosure and known limitations |

Final research experiments, human studies, model fine-tuning, the other students' pipelines, invented report findings and fabricated video URLs are outside this engineering task.

## Shared workspace update

Streamlit now has one Querying / Exploring tab with Foundation models, Handcrafted and Spectrogram subtabs. Aryan and Vedant replace their assigned modular placeholders on feature branches. Embedding EDA remains a placeholder.

The separate CLAP Embedding Atlas uses Apple's official Streamlit component with cached full-catalog UMAP/t-SNE layouts. Chromium verified clicked-point thumbnail/audio ID agreement, play/pause/resume, hidden-tab playback stopping and return to the foundation grid with no page errors. Projection caches preserve source fingerprints and settings. See [Atlas design and reproduction](EMBEDDING_ATLAS.md). This addition is Streamlit-only.
