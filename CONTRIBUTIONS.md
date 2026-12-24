# File contribution map

## Shared representation-only distribution — Tejas integration

`music_genome/portable/{database,bundle,prompts}.py`, `scripts/representations.py`, `scripts/check_portable.py`, `tests/test_portable.py` and `docs/REPRESENTATION_BUNDLE.md` add the SQLite storage/export/read workflow. Shared settings, Streamlit views, tile selection/playback and foundation analysis adapters make existing features usable without recordings/model weights. Aryan's measured features and Vedant's descriptor/tensor/PCA contents retain their original attribution; this integration packages their exact caches and preserves their existing metrics/preprocessing.

This map distinguishes original implementations from later integration; a shared file is not an independent contribution by every collaborator. The Git history remains the source for individual commits.

- **Tejas — Tejas Rao:** the foundation/shared baseline (`e3c100f`) and subsequent shared UI, Atlas, data preparation, query-preview and full-catalog integration.
- **Aryan — Aryan Grang:** original handcrafted implementation (`3e6ff2b`, `3399b8c`). Tejas later extends these files; the original method remains Aryan's contribution.
- **Vedant — Vedant Kollare:** spectrogram implementation and analysis commits on `feature/person-3-spectrogram` (`474f5fd` through `3cf4b25`). These contributions are integrated into the current main checkout; no branch switch is needed to run them.

The inventory records original ownership and subsequent integration in the current `main` checkout. Branch names and commit ranges identify provenance. Audio, model weights and generated feature caches are deliberately excluded.

Individual guides: [Tejas](README_TEJAS.md), [Aryan](README_ARYAN.md), and [Vedant](README_VEDANT.md). Shared setup: [README](README.md).

## Tejas — Tejas Rao

| File | Contribution / attribution |
| --- | --- |
| `.gitignore` | Exclude local audio, model weights, caches and environments. |
| `.streamlit/config.toml` | Shared Streamlit theme. |
| `COLLABORATOR_NOTES.md` | Collaboration contract |
| `CONTRIBUTIONS.md` | File ownership and shared-file extensions. |
| `README_TEJAS.md` | Foundation/shared implementation guide. |
| `app_gradio.py` | Lecture-style clickable canvas with shared retrieval and selected-track playback. |
| `app_native.py` | Native Python explorer: standard-library local server, independent of UI frameworks. |
| `docs/DATA.md` | Common FMA catalog |
| `docs/EMBEDDING_ATLAS.md` | Representation explorer |
| `docs/FEATURES.md` | Retrieval feature |
| `docs/FMA_DOWNLOAD.md` | Shared FMA Small download |
| `docs/FMA_PILOT.md` | FMA Small pilot |
| `docs/INTERFACES.md` | Grid and interface feature |
| `docs/PERSON_1_ACCEPTANCE.md` | Revised Tejas acceptance audit |
| `docs/SIMILARITY_DIAGNOSTIC.md` | Raw MERT similarity diagnostic |
| `docs/UI_EXPERIMENTS.md` | Lecture-inspired exploration controls |
| `docs/VALIDATION.md` | Validation scope |
| `docs/images/README.md` | UI evidence |
| `docs/images/embedding_atlas.png` | embedding atlas — generated visual evidence. |
| `docs/images/fma_pilot.png` | fma pilot — generated visual evidence. |
| `docs/images/fma_pilot_hilbert_grid.png` | fma pilot hilbert grid — generated visual evidence. |
| `docs/images/fma_pilot_raster_grid.png` | fma pilot raster grid — generated visual evidence. |
| `docs/images/fma_small.png` | fma small — generated visual evidence. |
| `docs/images/fma_small_hilbert_grid.png` | fma small hilbert grid — generated visual evidence. |
| `docs/images/fma_small_raster_grid.png` | fma small raster grid — generated visual evidence. |
| `docs/images/handcrafted_atlas.png` | handcrafted atlas — generated visual evidence. |
| `docs/images/handcrafted_query.png` | handcrafted query — generated visual evidence. |
| `docs/images/query_reference.png` | query reference — generated visual evidence. |
| `extract_features.py` | Run expensive model inference once, outside the interactive interfaces. |
| `music_genome/__init__.py` | Shared music exploration logic for all three interfaces. |
| `music_genome/atlas_media.py` | Serve only catalog thumbnails and audio on demand for Atlas's native tooltips. |
| `music_genome/atlas_sources.py` | ID-aligned reference representations shared by Atlas UI and preparation scripts. |
| `music_genome/audio.py` | Apply the same audio preparation to corpus tracks and uploaded queries. |
| `music_genome/dataset.py` | Read the shared manifest and preserve stable track IDs. |
| `music_genome/downloads.py` | Resume verified archive downloads with a small number of HTTP ranges. |
| `music_genome/encoders.py` | Small model adapters; corpus and query encoding share these methods. |
| `music_genome/exports.py` | Export the same filtered, ordered collection that the explorer displays. |
| `music_genome/features.py` | Save embeddings together with their identity and preprocessing information. |
| `music_genome/fma.py` | Adapt FMA metadata to the shared catalog; keep retrieval dataset-independent. |
| `music_genome/playback.py` | Resolve query audio independently of models, grids and interface frameworks. |
| `music_genome/projections.py` | Versioned 2D layouts; querying keeps using the original representation. |
| `music_genome/remote_zip.py` | Read selected ZIP entries over HTTP without downloading the whole archive. |
| `music_genome/settings.py` | Keep paths and model choices in one place. |
| `music_genome/tile_player_assets/playback.js` | playback.js |
| `music_genome/tile_player_assets/player.css` | player.css |
| `music_genome/tile_player_assets/player.js` | player.js |
| `music_genome/tile_player_assets/query.js` | query.js |
| `music_genome/ui/__init__.py` | Independent Streamlit views sharing the common catalog and playback modules. |
| `music_genome/ui/atlas.py` | Apple Embedding Atlas over selectable reference representations. |
| `music_genome/ui/eda.py` | Reserved view for embedding EDA; no research findings are precomputed here. |
| `music_genome/ui/foundation.py` | Foundation-model querying view. |
| `native_ui.html` | Foundation native-browser UI. |
| `prepare_fma.py` | Build the shared catalog from the verified, complete FMA Small download. |
| `prepare_fma_pilot.py` | Download only a small FMA pilot; never fetch the full 7.2 GiB audio archive. |
| `requirements-data.txt` | Data preparation dependencies. |
| `requirements-dev.txt` | Developer/browser-check dependencies. |
| `requirements-lock.txt` | Tested dependency snapshot. |
| `scripts/check_atlas.py` | Check real Atlas point selection, media playback and lazy tabs in Chromium. |
| `scripts/check_compute.py` | Benchmark available devices against the real pilot's CPU feature cache. |
| `scripts/check_handcrafted.py` | Check full-catalog handcrafted fingerprints, query playback and MP3 upload in Chromium. |
| `scripts/check_interfaces.py` | Smoke-test running local interfaces with real data and cached embeddings. |
| `scripts/check_tile_playback.py` | Check real tile playback, selection and layout changes in Chromium. |
| `scripts/diagnose_similarity.py` | Check cosine arithmetic independently and record each model's score baseline. |
| `scripts/download_fma.py` | Download all FMA Small tracks and metadata with published checksum checks. |
| `scripts/fma.py` | Run the complete FMA catalog through the existing extraction and UI pipeline. |
| `scripts/fma_pilot.py` | Run the FMA pilot with isolated data/caches and the existing model weights. |
| `scripts/prepare_atlas.py` | Prepare CLAP/Handcrafted UMAP and t-SNE layouts without starting Streamlit. |
| `scripts/render_layout_preview.py` | Save a real-data comparison using the same renderer as the interfaces. |
| `scripts/stop_streamlit.py` | Stop all local Streamlit servers while leaving other Python jobs alone. |
| `tests/conftest.py` | Small synthetic signals test mechanics, never retrieval quality. |
| `tests/test_atlas.py` | Check projection provenance and lazy, ID-bound Atlas media. |
| `tests/test_catalog.py` | Check catalog paging and library queries across many stable IDs. |
| `tests/test_core.py` | Protect ID alignment, feature-space boundaries and grid interactions. |
| `tests/test_downloads.py` | Verify resumed archive bytes, checksum failures and extraction recovery. |
| `tests/test_exploration.py` | Protect tag browsing, scan experiments and exported query evidence. |
| `tests/test_fma.py` | Check partial downloads, deterministic selection and absent FMA labels. |
| `tests/test_query_preview.py` | Protect query identity, bounded previews and raw score context. |
| `tests/test_tile_player.py` | Verify canvas/control alignment without requiring a browser runtime. |
| `validate_local.py` | Check real cached features and query preprocessing; do not infer retrieval quality. |

## Aryan — Aryan, with Tejas integration

| File | Contribution / attribution |
| --- | --- |
| `README_ARYAN.md` | Handcrafted representation structure, queries and setup. |
| `music_genome/handcrafted.py` | Aryan: interpretable handcrafted descriptors, frozen preprocessing and weighted group distance. |
| `music_genome/ui/handcrafted.py` | Aryan (Aryan): handcrafted-descriptor querying view. |
| `scripts/handcrafted.py` | Aryan: build the handcrafted-feature cache for a dataset, without touching the shared entry points. |
| `tests/test_handcrafted.py` | Aryan handcrafted descriptors: synthetic fixtures only, no dataset needed. |

## Vedant — Vedant

| File | Contribution / attribution |
| --- | --- |
| `app_gradio_spectrogram.py` | Vedant Gradio app: spectrogram tiles, HOG/LBP retrieval and enlarged time-frequency plots. |
| `app_native_spectrogram.py` | Vedant native desktop app (Tkinter + Pillow) over the shared Explorer and spectrogram caches. |
| `docs/SPECTROGRAM.md` | Vedant: Spectrogram-based computer vision |
| `docs/SPECTROGRAM_ANALYSIS.md` | Vedant meta-analysis: what the six spectrogram spaces retrieve |
| `docs/images/spectro_analysis_agreement.png` | spectro analysis agreement — generated visual evidence. |
| `docs/images/spectro_analysis_genres.png` | spectro analysis genres — generated visual evidence. |
| `docs/images/spectro_analysis_hubness.png` | spectro analysis hubness — generated visual evidence. |
| `docs/images/spectro_analysis_overlap.png` | spectro analysis overlap — generated visual evidence. |
| `docs/images/spectro_analysis_retrieval.png` | spectro analysis retrieval — generated visual evidence. |
| `docs/images/spectro_analysis_robustness.png` | spectro analysis robustness — generated visual evidence. |
| `docs/images/spectro_analysis_robustness_csls.png` | spectro analysis robustness csls — generated visual evidence. |
| `extract_spectrograms.py` | Vedant offline extraction: feature images for STFT/Mel/CQT, then HOG and LBP caches. |
| `music_genome/spectro/__init__.py` | Vedant: time-frequency images and classical image descriptors for retrieval. |
| `music_genome/spectro/analysis.py` | Meta-analysis metrics for the six spectrogram spaces. Pure functions; no UI, no caching. |
| `music_genome/spectro/descriptors.py` | HOG and LBP descriptors computed on the uint8 feature image, never on a plot. |
| `music_genome/spectro/display.py` | Display-only rendering: spectrogram tiles and the enlarged plot with real axes. |
| `music_genome/spectro/native_audio.py` | One local audio player for the native app: decode via the shared loader, play a WAV. |
| `music_genome/spectro/store.py` | Versioned caches for spectrogram feature images and their six descriptor spaces. |
| `music_genome/spectro/transforms.py` | Turn one canonical excerpt into STFT, log-Mel and CQT arrays and feature images. |
| `music_genome/ui/spectrogram.py` | Integrated spectrogram explorer; Vedant’s original view with later shared UI and descriptor extensions. |
| `scripts/spectro_analysis.py` | Vedant meta-analysis of the six spectrogram spaces (reads caches; never re-extracts the corpus). |
| `tests/test_spectro_analysis.py` | Meta-analysis metrics on tiny hand-checked fixtures. |
| `tests/test_spectrogram.py` | Vedant checks (P3-T1 to P3-T7) on synthetic signals; mechanics only, not retrieval quality. |
| `tests/test_spectrogram_interfaces.py` | Vedant interfaces: Gradio and native handlers share one Explorer and agree on results. |

## Shared files extended by Vedant

| File | Contribution / attribution |
| --- | --- |
| `README.md` | Shared project entry point and setup. |
| `app_streamlit.py` | Tabbed Streamlit shell; each representation owns an independent view module. |
| `music_genome/explorer.py` | One controller for ordering, queries, selection and all three interfaces. |
| `music_genome/grid.py` | Shared square metadata cards, grid placement and click mapping. |
| `music_genome/runner.py` | Launch shared entry points with an isolated FMA dataset and feature cache. |
| `music_genome/similarity.py` | Exact cosine retrieval in one model's feature space. |
| `music_genome/tile_player.py` | Streamlit adapter for one Pillow canvas and one browser audio player. |
| `requirements.txt` | Runtime dependency constraints. |
| `tests/test_interfaces.py` | Exercise UI state transitions against a tiny test-only feature matrix. |

## Provided project material

| File | Contribution / attribution |
| --- | --- |
| `Music_Genome_Project_Brief.md` | Provided brief/specification; integration edits are maintained by Tejas. |
| `Visual_Intelligence_Studio_Mini_Project_Assignment_Final.pdf` | Provided brief/specification; integration edits are maintained by Tejas. |
| `ideas.md` | User-curated planning notes; left untouched by integration. |

## Current application and result schemas

All three representation families are integrated. Streamlit uses Dataset, Querying / Exploring, Embedding Atlas, Similarity paths and Analysis. Querying uses a representation selector, a left control rail, a result grid and a collapsible inspector. Analysis uses question-led tabs; navigation/steering are in Similarity paths. See [current interface](docs/INTERFACES.md).

The 100-query ranking study is `music_genome/analysis/meta/song_correlation_results.json` (schema 2): 7,987 shared catalogue IDs, 100 query IDs, 15 spaces/105 method pairs, and seven handcrafted variants/21 ablation pairs. Query and catalogue IDs are shared across its three UI subtabs. The separate older five-space agreement/attribute snapshot remains explicitly labelled as 50 queries. The final report PDF lives in `docs/report/`; report source, plots and build materials are stored separately in the local submission folder.

## Shared-file details

| File | Vedant extension to Tejas's baseline |
| --- | --- |
| `music_genome/explorer.py` | Spectrogram store/encoder adapters, subset ID handling, CSLS-aware ranking and thumbnail callbacks |
| `music_genome/grid.py` | Optional square-card renderer, while retaining one ordering/traversal/click map |
| `music_genome/similarity.py` | CSLS offsets and optional correction for ranking |
| `music_genome/runner.py` | Spectrogram extraction, native/Gradio and analysis commands |
| `music_genome/tile_player.py`, `app_streamlit.py` | Explicit UTF-8 reads |
| `requirements.txt` | Spectrogram image/plot dependencies |
| `tests/test_interfaces.py` | Spectrogram subtab state and missing-cache integration checks |
| `README.md` | Original link to the implemented Spectrogram view; now consolidated into the shared project guide |

Tejas's later edits in Aryan's files add atomic/resumable parallel full-catalog extraction, cache validation, content-cached upload features, separate query/result fingerprints, control explanations, reset behaviour and regression tests. `scripts/check_handcrafted.py` is a Tejas integration check.

AI assistance is disclosed in the individual guides. Perceptual evaluation, reports and showcase submissions remain each person's responsibility; implementation checks and another contributor's reported research results must not be presented as one's own study.

## STFT UI integration follow-up

Tejas integration on the Vedant branch sets STFT + HOG as the shared Streamlit subtab default, aligns `music_genome/ui/spectrogram.py` and `app_streamlit.py` with the main UI, preserves safe query-upload replacement/reset behaviour, and adds `scripts/validate_spectrograms.py` and `scripts/check_spectrogram_ui.py`. `music_genome/runner.py` exposes these checks as `spectro-validate` and `spectro-browser`. The original transforms, HOG/LBP descriptors, CSLS policy and cache schema remain Vedant's implementation.

## Query pictures and tensor/PCA descriptors

The current Vedant branch adds a visible query spectrogram for library and uploaded audio, direct pooled-intensity vectors, and reference-fitted PCA of full 128×256 tensors. These are shared integration additions (Tejas/Codex) built on Vedant's numerical transforms, cache adapters and shared ranking interface.

| Files | Addition |
| --- | --- |
| `music_genome/spectro/pca.py` | Adaptive reference-only PCA fitting and frozen query projection |
| `music_genome/spectro/descriptors.py` | 2,048-value pooled pixels and learned PCA options beside the original HOG/LBP |
| `music_genome/spectro/store.py` | Versioned fitted model, variance metadata and model-checksum validation |
| `extract_spectrograms.py` | Build selected descriptor spaces from cached images without touching existing feature arrays |
| `music_genome/ui/spectrogram.py` | Persistent, separate query picture and descriptor dropdown |
| `scripts/validate_spectrograms.py`, `scripts/check_spectrogram_ui.py` | PCA/corpus invariants and real query-picture/playback checks |
| `scripts/spectro_analysis.py` | Frozen PCA projection for perturbed queries |
| `tests/test_spectrogram.py`, `tests/test_interfaces.py` | Reconstruction variance, frozen model, direct intensities and UI retention checks |
| `README_VEDANT.md`, `README.md` | Individual guide and explicit Vedant file contribution table |

See [README_VEDANT.md](README_VEDANT.md) for the complete original-versus-integration breakdown. The earlier six-space study is preserved as Vedant's reported work and is not claimed as evaluation of the new representations.

## Panel workspace and extended Atlas integration

Tejas/Codex shared integration adds `music_genome/ui/workspace.py`, `music_genome/ui/fullscreen.js` and `scripts/check_workspace.py`. The three querying views now reuse these panel controls, query collapse and fullscreen; `app_streamlit.py` puts Spectrogram first. Image-only spectrogram cards remain in Vedant's display module, while hover/focus metadata and playback use the existing shared tile component.

`music_genome/atlas_sources.py`, `projections.py`, `atlas_media.py`, `ui/atlas.py`, `scripts/prepare_atlas.py`, `scripts/check_atlas.py` and Atlas/interface tests extend the common map pipeline to MERT and all spectrogram descriptors. This is shared UI/map integration over each person's existing feature extractor, not new authorship of those representations.

`music_genome/atlas_component.py` and `music_genome/atlas_assets/preview.css` are shared integration styling for translucent, offset point previews. They reuse the official Atlas component and its placement logic across every representation, leaving feature tensors and source thumbnails unchanged.

## Foundation Analysis and analysis router

Tejas/Codex adds `music_genome/analysis/foundation/{metrics,language,ui}.py`, `scripts/analyse_foundation.py`, `scripts/check_analysis.py`, `tests/test_foundation_analysis.py` and `docs/FOUNDATION_ANALYSIS.md`. Geometry, full-catalog retrieval/hubness, artist-disjoint prediction and CLAP language correspondence use existing frozen feature caches. Aryan’s comparison/ablation code moves into separate comparison/handcrafted analysis folders, retaining compatibility imports and original attribution. Its comparison now uses a declared seeded 1,500-song sample to bound memory. The common router is `ui/eda.py`; fullscreen controls were removed from the workspace.

## Foundation semantic and listening experiments

Shared Tejas/Codex integration adds `analysis/foundation/experiments.py`, `semantic.py`, `lab_ui.py`, `charts.py` and `scripts/analyse_experiments.py`. That earlier revision organised Analysis into Foundation models → CLAP/MERT, handcrafted ablation, and comparison last (superseded by the current question-based router); labels plot axes; refines metric help; and removes duplicate summaries. New planted tests verify waypoint retention, no reused bridge songs, normalised interpolation, semantic steering, source-file preservation and crossfade length. The prepared English text bank and centering reports reuse frozen reference representations. Playback consists of retrieved original recordings and explicitly labelled waveform crossfades, not generated music.

## Listening preview comparison

Tejas/Codex adds matched seeded random routes, waypoint/source previews, separate navigation/steering tabs, and a shared audio-clock timeline component under `analysis/foundation/`. `experiments.montage_with_timeline` keeps audio construction and displayed track intervals consistent; pure tests verify random-control endpoints, repeatability and exact sample timing. Both comparison players reuse `timeline_player.py` and its scoped assets.

The listening-table follow-up adds `analysis/foundation/recording_table.py` and `player_assets/table.{js,css}` as a shared inline preview adapter over the existing browser audio controller. Waypoints, results and random controls reuse it; automatic montage caching and collapsible math remain in `lab_ui.py`.

The steering refinement expands the cached CLAP contrast bank to 16 bidirectional pairs, adds `semantic.direction_prompts`, includes orientation in result identity, and removes foundation geometry/neighbourhood/centering panels and their preparation work. Reverse uses the negative of the same cached direction; it does not fit a new axis. Tests and the browser checker cover sign reversal, new prompts, stale-result invalidation and panel removal.

`music_genome/ui/song_picker.py` unifies metadata autocomplete across Streamlit query and analysis song inputs. `experiments.path_targets` and `route_scores` share the intermediate path used to plot guided/random cosine fit; the lab also shows those scores in random-route rows.

### Shared explorer presentation

Tejas adds the shared compact browse controls and result/inspection cards (`ui/workspace.py`, `ui/theme.css`), interactive handcrafted display and explanation (`ui/handcrafted_visuals.py`, `ui/handcrafted_representation.py`), and connected analysis cards (`ui/chart_panel.py`). Aryan’s descriptor definitions, frozen preprocessing and calibrated weighted distance are reused without modification. Query and result views share all 115 descriptor cells and the same display scale.
