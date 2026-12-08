# Music Genome — Person 1: Foundation Model Retrieval

**Agent role:** Build the learned audio and audio–text representation explorer.  
**Primary output:** Independent end-to-end native Python, Gradio and Streamlit application with MERT and CLAP retrieval.  
**Out of scope:** Handcrafted descriptor retrieval, spectrogram-image feature retrieval, final research experiments, model fine-tuning and music generation.

## 1. Agent mandate and project context

Music Genome is a Visual Intelligence Studio mini-project investigating how different computational representations change the meaning of musical similarity. The team has three independent methodological prongs: (1) pretrained audio and audio–text embeddings, (2) handcrafted musical/acoustic descriptors, and (3) waveform-derived time–frequency images and computer vision. Your responsibility is the prong named in this document, including its complete end-to-end application. Do not implement the other students' feature pipelines or reduce your work to a backend module for a shared frontend.

Read this document as an engineering requirements specification. Implement working code, not just a design proposal. Inspect the existing repository and local data first; preserve useful existing code and conform to the common manifest if it already exists. Do not assume that a model, dataset, GPU, internet connection or optional dependency is available. Record assumptions, missing inputs, and any deviations in the README. Do not invent data or benchmark results. Do not implement the proposed final comparative research analyses, human studies, model probing or other research extensions unless separately requested. Provide the functionality and reproducible outputs needed for later analysis.

Normative language: **MUST** = required for completion; **SHOULD** = recommended default; **MAY** = optional enhancement after all mandatory acceptance checks pass.

### 1.1 Repository references and immediate implementation task

Before coding, read these files in the existing repository (resolve paths relative to the repository root):

- `visualai_MusicExplorer/Music_Genome_Project_Brief.md` — project context; follow the implementation priorities in **section 7**.
- `visualai_MusicExplorer/Visual_Intelligence_Studio_Mini_Project_Assignment_Final.pdf` — assignment rubric and mandatory deliverables.
- `lec11/` — inspect the lecture UI examples, grid layout and ordering/query code. Reuse the relevant interaction and ordering conventions where appropriate; do not invent the contents of the lecture files. If any reference is missing, report the missing path and proceed with the explicit requirements below where possible.

This revision takes precedence over earlier thumbnail, ordering and pilot instructions in the project brief. The assignment's mandatory functionality still applies. Focus on **Person 1's component only**. Start with a small real-audio subset, suggested 20–50 tracks or the existing smaller agreed subset, and get the end-to-end grid, query and playback working before expanding. Create a new local virtual environment if useful; reuse a compatible existing environment only if appropriate. Do not download the full dataset or build the other two components in this phase. Preserve the longer-term target and remaining requirements as later milestones, not prerequisites for the first working pilot.

## 2. Corpus and shared interoperability contract

### 2.1 Dataset selection

- Shared corpus: [FMA Small](https://github.com/mdeff/fma), with 8,000 original thirty-second MP3s and a validated 7,988-track reference catalog. Use `scripts/download_fma.py` and `prepare_fma.py`; retain all exclusions in the inventory.
- Only supplied genre tags are available; instrument/mood labels remain unknown. Follow the shared Streamlit subtab and feature-branch integration contract in `COLLABORATOR_NOTES.md` and Section 8 of the project brief.
- Target: start with a small real-audio subset (suggested 20–50 tracks); then expand to a common 500-track pilot, followed by approximately 12,000 valid tracks if feasible (more than 10,000 is encouraged, not a hard assignment requirement). All students SHOULD use the same corpus, IDs and canonical excerpts. Reuse the agreed team manifest where available. Do not silently change it. If a local fallback is used, identify it explicitly and report which items differ.
- For a new manifest, use a recorded sampling seed and stable sorted source IDs; prefer a reasonable spread of available genres and avoid overconcentration in a single artist. Do not claim a statistically representative sample without checking. Keep corpus selection independent of retrieval performance.

### 2.2 Canonical audio and metadata

One item = one recorded track represented by a deterministic excerpt, normally 30 seconds. If constructing a new manifest, use the centred 30-second excerpt for longer tracks and the available audio for shorter tracks. If the team has chosen a different excerpt rule, use that rule instead. Record the original start time and actual valid duration. Preserve original excerpt audio; resample/downmix per extractor. Do not pad the canonical file solely to satisfy a model; any padding is extractor-specific and must be documented. Validate decoding, finite samples, duration and non-silent content (define a configurable silence threshold); report excluded tracks with reasons. Never overwrite raw source audio.

Use UTF-8 `metadata.csv` (or agreed Parquet equivalent). Paths are relative to a configurable dataset root. IDs are strings, not integer row indices.

| Field | Type / semantics |
|---|---|
| `track_id` | Stable unique string; use agreed source-derived namespace, e.g. `fma_000002` |
| `source_dataset`, `source_track_id` | Source identity |
| `title`, `artist`, `album` | Nullable strings |
| `genre_tags`, `instrument_tags`, `mood_tags` | JSON string arrays in CSV; empty array for known absence, null for unknown |
| `audio_path` | Relative path to canonical excerpt file |
| `excerpt_start_s`, `excerpt_duration_s` | Nonnegative start and positive valid length in seconds |
| `licence` | Original licence identifier/URL where available, otherwise null |

Additional fields may be present. Use `track_id` to join metadata, caches, thumbnails and results; validate uniqueness. Never assume identical row order across independent feature caches. Preserve the complete manifest and export the usable ID intersection for comparison across prongs. Record all failures in `cache/failures.jsonl` or equivalent with track ID, stage and diagnostic. Do not remove failed rows from the shared manifest silently.

### 2.3 Cache contract

Each feature configuration MUST write a separate, versioned cache. Suggested structure:

```text
cache/<representation_id>/
  features.npy         # float32, shape [N, D], finite values
  track_ids.json       # ordered JSON list of N unique strings
  spec.json            # schema/configuration and provenance
  thumbnails/          # Person 3 spectrograms; optional detail visuals for Persons 1 and 2
  ...                  # scaler, model metadata, transforms, per-group arrays, as needed
```

`spec.json` MUST include representation ID, cache schema version, extractor/model ID and version/revision where available, exact preprocessing settings, dimensionality, metric, score direction, manifest fingerprint, number of valid items, dependency versions and any required fit statistics or scaler references. Use safe file names or a thumbnail mapping rather than treating arbitrary IDs as paths. A cache is invalid if IDs, input manifest, representation or preprocessing do not match; explain how to rebuild it. Write temporary files and atomically replace completed outputs where practical. Support resumable extraction (per-item checkpoints or chunks), deterministic concatenation and an explicit rebuild option. Avoid loading untrusted pickle/joblib caches; store numeric parameters in JSON/NPZ where possible.

## 3. Common functional requirements (all three interfaces)

| ID | Requirement |
|---|---|
| C01 | Load validated local metadata, available features and any required thumbnail assets; display valid item count, active representation and cache status. |
| C02 | Original grid: stable manifest order. Raster traversal places this order left-to-right, top-to-bottom; Hilbert traversal is also available (C14). |
| C03 | Random grid: shuffle filtered eligible IDs with an optional seed; reproducible when seed is fixed. |
| C04 | Similarity grid: rank eligible items by the active query and metric. Use a selected item or external query; if none, prompt the user to choose a reference. |
| C05 | Select any displayed track using its stable ID; show the square tile, title, artist, available tags, excerpt info, relevant feature details and playback control. Selection alone should not silently replace an active query; provide an explicit "Find similar" action. |
| C06 | Top-K query-by-example (default K=20, configurable up to a sensible limit such as 200). Exclude the reference item itself; allow fewer results if the filtered corpus is smaller. Show rank and raw score with its direction. |
| C07 | Metadata search/filter by title, artist and available tags. Apply filters to the candidate universe before ranking; document AND/OR rules. Distinguish literal metadata matching from acoustic/semantic similarity. |
| C08 | Show a ranked result grid and/or highlight results in the current grid, with an explicit query description, representation, metric and active filters. |
| C09 | Pagination or bounded visible square grid (e.g. 16 or 64 cells per page); page navigation and visible result count. Do not instantiate thousands of UI elements or audio players. |
| C10 | Reset query and filters, return to original corpus, and change grid arrangement without accidentally losing valid selection. Invalidate stale results when representation or query settings change. |
| C11 | Provide a working play/pause (or play/stop) control for the currently selected tile in every interface. Resolve audio by stable track ID, use one player, stop/reset previous audio on selection change, and do not autoplay. If a file is missing, restricted or unsupported, show why; never play a different track. |
| C12 | Handle no results, missing files/tags, invalid or oversized uploads, missing caches, incompatible feature configurations and failed queries with actionable messages. |
| C13 | Implement the prong-specific querying and representation requirements below; ensure all core queries are available in native Python, Gradio and Streamlit. |
| C14 | Provide a visible Raster / Hilbert traversal selector, independently of original, random or similarity ordering. Use the same selected features, candidate IDs, ranks and scores for both traversals. |
| C15 | Follow the interaction conventions of `lec9/, lec10, lec11/` after inspecting it, including grid selection and querying. Keep the UI compact and understandable. |

**Grid presentation:** Render square metadata tiles (title, artist, optional short genre/tag and rank/score when applicable). A raster image, album cover, generated spectrogram or fingerprint thumbnail is **not required** in the main grid. Optional detailed feature plots belong in the detail panel. Indicate the selected tile and query results consistently; truncate long labels safely and show full text in the detail panel. Keep square tiles visually consistent between Gradio, Streamlit and native Python. A scatterplot is optional and does not replace the grid.

### Ordering, traversal and query interaction

Implement ordering and traversal as two separate controls, unless the lecture examples expose an equivalent combined selector:

- **Ordering:** original (manifest order), random (seeded shuffle), similarity (descending similarity or ascending distance, using the active query and feature configuration).
- **Traversal:** raster or Hilbert. Raster maps the ordered IDs row-major. Hilbert maps the same ordered IDs to a deterministic space-filling curve on a power-of-two square grid. A Hilbert traversal alone does not compute similarity or cluster the corpus.
- Use a common page size/grid side (e.g. 4×4 or 8×8) for comparisons. Paginate the ordered ID list first, map that page to cells using the selected traversal, and leave unused cells empty/nonselectable. The Hilbert mapping must be a bijection over occupied cells; no dropped or repeated IDs. Document orientation and use the lecture implementation if suitable.
- A query may be issued from any traversal. Compute candidate filtering and ranking once, then pass the ordered results to the same grid placement and rendering code. Changing only traversal must preserve rank, score, query state, filter state and the selected ID. Clearly display rank on result tiles even when the layout is not row-major.
- Use an explicit query action (e.g. Find similar) after selecting a tile; selection shows details and enables playback without forcing a query. Expose query reset, metadata search, active representation and top-K as appropriate. No separate feature extraction or ranking implementation per layout.

### 3.1 Retrieval contract

Within this student's repository, all three interfaces MUST call the same backend. A suggested public API (names may be adapted consistently):

```python
load_catalog(manifest_path, dataset_root) -> Catalog
load_representation(cache_dir, representation_id) -> FeatureStore
encode_audio(audio_path, representation_id, **options) -> QueryVector
search(query, representation_id, k=20, filters=None, **options) -> list[SearchResult]
order_ids(ids, mode, seed=None, ranked_results=None) -> list[str]
place_grid(ordered_ids, traversal, side, page=0) -> list[GridCell]
resolve_audio(track_id) -> Path
get_item(track_id) -> TrackDetails
```

`SearchResult` contains `track_id`, `rank`, `score`, `metric`, `representation_id`, and optional explanation. The ranking direction MUST be explicit (higher for cosine similarity, lower for distance). Ties must be deterministic, e.g. sort by stable ID. Reject invalid/nonfinite query vectors; handle zero-norm vectors explicitly. Never compare features from incompatible spaces. Metadata-only filtering should not require a feature model to be loaded. Provide a machine-readable result export (CSV or JSON) with query configuration, IDs, scores and ranks so future evaluation is reproducible. Do not describe an uncalibrated similarity score as a probability or percentage confidence.

## 4. Implementation and operating requirements

### 4.1 Execution formats

- **Native Python:** independent runnable Python application in a virtual environment. Recommended desktop GUI: Tkinter + Pillow (verify Tk availability on the host). Include grid, controls, selection, detail panel and the required queries. A static figure or command-line-only retrieval script is not the proposed native explorer. Native playback MUST be provided using a simple supported local audio library or player; verify it on the target host. Explain any platform prerequisites.
- **Gradio:** interactive browser application with equivalent core functionality. Correctly map selected gallery entries to the currently rendered IDs, not original dataset indices.
- **Streamlit:** equivalent interactive application. Manage query, page and selection with session state; cache immutable feature stores or model resources, not user-specific mutable query results. Explicitly trigger expensive queries rather than on every rerun.
- Keep models/features out of the UI layer. Use one backend and reusable grid, query, audio playback resolution and metadata functions. Differences in widget style are acceptable; retrieval results for identical settings must agree.

### 4.2 Repository and CLI

Suggested structure; preserve sensible existing conventions if already present.

```text
music-genome-<prong>/
  data/                      # gitignored source/local manifest and excerpts
  cache/                     # gitignored generated files
  prepare_fma.py
  extract_features.py
  src/                       # catalog, features, retrieval, grid, visualisation
    catalog.py               # metadata and stable ID lookup
    audio.py                 # decode, excerpt and playback path resolution
    features.py              # prong-specific feature functions
    retrieval.py             # filtering, distance and ranking
    grid.py                  # shared ordering and raster/Hilbert placement
    ui_state.py              # shared query and selection rules
  app_native.py
  app_gradio.py
  app_streamlit.py
  tests/
  requirements.txt
  README.md
  .gitignore
```

Document reproducible commands (actual CLI may vary, but README and implementation must agree):

```bash
python -m venv .venv
# activate .venv using the command for the operating system
python -m pip install -r requirements.txt
python scripts/download_fma.py
python prepare_fma.py
python extract_features.py --model CLAP
python extract_features.py --model MERT
python scripts/prepare_atlas.py
python app_native.py
python app_gradio.py
python scripts/fma.py serve
python -m pytest -q
```

Use Python 3.12 for the current shared implementation, declare versions, and provide a CPU path. GPU acceleration may be optional or recommended for neural feature extraction. Avoid unrestricted downloads during app startup; document explicit model/data acquisition steps. Use local-only app binding by default; do not expose uploads or copyrighted audio via public sharing links automatically. Validate upload type, decoded duration, and size (suggested defaults: 30-second analysis and 50 MB file cap); use temporary files and clean them up. Keep user uploads out of the reference corpus unless explicitly requested. Support only tested formats and report decoder prerequisites.

### 4.2.1 Collaborator's note — mandatory modularity and coding conventions

All collaborators and coding agents MUST comply with these conventions. Keep code as simple as possible: small plain functions, clear names, minimal dependencies and no unnecessary framework layers or abstractions. Comment each logical code block in simple, terse language explaining its purpose; avoid verbose comments, generated boilerplate and redundant explanations of obvious statements.

- Keep feature extraction, metadata/audio loading, filtering, similarity ranking, ordering, grid placement and UI rendering in separate cohesive modules. UI adapters call the same functions; they do not copy or reimplement algorithms.
- Every ordering method uses the same catalog, feature-store contract, query state, candidate selection and ranking utilities. Raster/Hilbert differ only in coordinate placement. Use one reusable ordering/placement implementation with a documented interface for every collaborator. Do not tie ordering functions to MERT, handcrafted features or spectrograms.
- Keep each student's distinct feature pipeline and independent implementation intact. Agree on the interface and conventions together; do not submit identical copies of a shared project or assume other collaborators' code has been written. Document dependencies and interface changes in the README and collaborator notes.
- Use stable IDs at module boundaries; do not rely on UI indices. Keep feature and ordering functions independently testable. Use a small number of clear configuration parameters instead of hard-coded paths or complex configuration systems.

### 4.3 Scale, reliability and usability

Extract/cache offline; use batching and bounded memory. Exact vectorized top-K is the baseline for the proposed corpus. Avoid constructing an N×N similarity matrix just to answer a query. Approximate indexes are optional and must be checked against exact results. Record pilot extraction time, device, memory/cache sizes and query latency with observed results, not invented estimates. For a warm cache, aim for interactive query responses (provisional target under 2 seconds for ordinary track-level ranking on the measured machine, excluding model inference and disk rendering); report actual timings and optimize if needed. Large uploads or neural inference should show a busy state or clear feedback. Preserve state when a recoverable error occurs.

### 4.4 Responsible use and deliverables

Do not distribute raw audio unless permitted by the individual track licence. Keep restricted inputs and generated files out of Git; document permissions for cached derivatives and demo audio separately. No external API credentials in the repo. Record the dataset, model/feature versions, configuration, limitations, AI assistance and tests. Each student submits a distinct repository, native Python app, Gradio app, Streamlit app, individual 3–5 page report and individual approximately 3-minute showcase video with YouTube link. Prepare README instructions and screenshots; do not fabricate the report findings, video URL or experimental claims. The student must validate and understand AI-assisted code and disclose its use.

## 5. Person 1: technical requirements

### 5.1 Representation design

Use two separate pretrained representation spaces. Both are required; if model acquisition or compute prevents one from running, explicitly report that blocker rather than replacing it with simulated embeddings.

| Configuration | Input | Feature output | Query modes |
|---|---|---|---|
| `mert_audio` | Waveform | Music-specific learned embedding | Reference track, uploaded audio |
| `clap_audio_text` | Waveform or text | Aligned audio–text embedding | Reference track, uploaded audio, natural language |

Use [MERT-v1-95M](https://huggingface.co/m-a-p/MERT-v1-95M) as the initial MERT checkpoint and a documented **music-capable** [LAION CLAP](https://github.com/LAION-AI/CLAP) checkpoint, e.g. its music checkpoint if available. Pin the exact checkpoint identifier/revision and inference library after verifying compatibility. Do not assume that any arbitrary CLAP checkpoint is music-specialised. Use one consistent CLAP model for both modalities; text embeddings from a different checkpoint are not interchangeable. No training is required. Never mix MERT and CLAP vectors directly or pass text to MERT.

### 5.2 Audio preprocessing and inference

- Decode the canonical excerpt and convert to the mono/channel layout required by the selected checkpoint. Read its required sample rate from verified configuration (MERT-v1-95M is designed for 24 kHz; many LAION CLAP checkpoints use 48 kHz; confirm the exact selected models). Resample with an appropriate anti-aliasing method. Use documented input amplitude conventions and processor operations; do not introduce arbitrary loudness normalisation.
- MERT: start with final-layer hidden states, temporal mean pooling over valid frames, and L2 normalisation. For practical memory use, divide the 30-second excerpt into deterministic, non-overlapping windows (candidate default 5 seconds); aggregate valid window/frame contributions with duration or valid-frame weights. If a checkpoint has a different supported input regime, follow it and record the exact rule. Do not include padded frames in pooling. Test whether attention masks are supported; if unavailable, use supported variable-length input or document the padding treatment.
- CLAP: use the model's native audio feature processor and audio embedding output. Many checkpoints have a fixed or maximum window near 10 seconds. Use the documented mode with deterministic windowing/cropping/fusion; if aggregating multiple windows, pool their embeddings consistently, weight by valid duration, then L2-normalise the result. Verify processor randomness and disable or control it. Avoid double feature extraction or incorrectly applying generic waveform preprocessing on top of the checkpoint processor.
- Use `eval()` and inference/no-grad mode, choose CPU/CUDA/MPS only when tested and supported, and provide configurable batch/window size and device. Use float32 for persisted embeddings. Explicitly fail or log invalid audio/zero/nonfinite vectors. No random vectors, random model initialization or placeholder embeddings in real caches.
- Optional use of remote model code must be documented and reviewed/pinned; do not enable arbitrary code execution blindly. Document checkpoint licences and storage requirements.

Required extraction operations: `encode_mert_audio()`, `encode_clap_audio()`, `encode_clap_text()`, or equivalent well-defined adapters. Text encoding uses the matched tokenizer, preprocessing and pooled embedding output. The same adapters MUST serve offline and interactive uploaded-audio processing. Check dimensionality at runtime; do not hardcode an unverified dimension.

### 5.3 Cache and search

Cache each model independently, indexed by track ID, with unit vectors and model configuration. For MERT, include pooling/window parameters; for CLAP, include processor/checkpoint revision and deterministic windowing. A representative cache layout:

```text
cache/mert_audio/{features.npy,track_ids.json,spec.json}
cache/clap_audio_text/{features.npy,track_ids.json,spec.json}
# No image thumbnail cache required for metadata tiles.
```

Exact cosine similarity for L2-normalised vectors: `scores = E @ q` with a finite unit query vector. Apply filters and stable tie-breaking. Keep scores in their native range; they are not probabilities. ANN/FAISS is optional after exact search works; do not use an approximate index to fake scores.

### 5.4 Required query modes

| ID | Mode | Behaviour and acceptance condition |
|---|---|---|
| P1-Q1 | Query by example | Select a track, choose MERT or CLAP, retrieve ranked top-K in that space; exclude the selected ID. |
| P1-Q2 | Audio upload | Analyse an audio excerpt with the selected model using the same pipeline as the corpus; show uploaded audio details and results; no image thumbnail required. Same preprocessed input must reproduce its cached representation within a documented numeric tolerance. |
| P1-Q3 | Natural-language search | Enter a nonempty text phrase, encode using the matching CLAP text encoder, rank CLAP audio vectors. Disable text controls or show an explicit message when MERT is selected. |
| P1-Q4 | Representation switch | Select MERT/CLAP and rerun the valid reference/audio query in the new space; if a text query is active, do not silently transform it into a MERT query. |

Example text queries: `slow acoustic guitar instrumental`, `upbeat electronic dance music`, `relaxed jazz with piano`. No LLM is needed to rewrite the query. Optional tag filters apply to candidates, but text retrieval MUST use embeddings rather than string matching against tags. Do not claim the model understands a phrase merely because a result was returned.

### 5.5 Visualisation and interface specifics

- Main grid: square metadata tiles only. No spectrogram generation, album art or embedding-image generation is required for grid rendering. This keeps the first implementation lightweight.
- Detail panel: track metadata, selected-track audio playback, active model/checkpoint, embedding dimension, query mode, raw similarity score and result rank when applicable. Optionally show an embedding fingerprint with consistent scaling; do not label arbitrary embedding dimensions as musical attributes.
- Query controls: model selector, reference/upload/text mode, query input, K, filters, search/reset and grid layout. Show the active reference separately from the results; uploaded/text queries do not have corpus IDs. Native, Gradio and Streamlit each expose all four required query behaviours.
- Optional after completion: PCA/UMAP overview, cached layer selection or alternate pooling. Do not implement probing, embedding arithmetic or cross-prong comparison as mandatory requirements.

## 6. Person 1: component tests and acceptance criteria

| ID | Check |
|---|---|
| P1-T1 | Each verified checkpoint loads with documented processor; inference works on one valid real audio excerpt when weights available. |
| P1-T2 | Audio embeddings have consistent finite dimensions and unit norms; valid-frame/window pooling is verified against a small manual fixture or reference calculation. |
| P1-T3 | Cached feature and newly encoded feature agree for identical canonical audio with identical preprocessing; document tolerance and device. |
| P1-T4 | CLAP audio and text outputs share the expected dimension and checkpoint; text query returns real ranked candidates using audio embeddings. |
| P1-T5 | MERT text querying is rejected and model switching cannot reuse incompatible embeddings; both caches remain independently selectable. |
| P1-T6 | Invalid audio, empty text, failed model downloads, unavailable devices and missing caches are handled without misleading fallback scores. |
| P1-T7 | Exact cosine results match independent NumPy reference on a small set; all IDs map to the correct metadata tiles and audio files. |
| P1-T8 | Pilot extraction produces provenance and failure logs for both representations; any partial coverage is explicitly identified. |

Suggested dependencies: NumPy, soundfile, librosa, PyTorch, Transformers, checkpoint-compatible CLAP library, scikit-learn, Pillow, Matplotlib, Gradio, Streamlit, pytest. Use a backend abstraction to allow fixture testing without neural dependencies. Pin versions after testing, including compatible audio-decoding and Torch dependencies.

## 7. Common verification and definition of done

Use a tiny synthetic fixture corpus for deterministic tests (e.g. generated sine waves, pulses, silence and stereo variants); this is only a test fixture, never a substitute for the real corpus. Use a small permitted real-audio smoke-test subset first (suggested 20–50 tracks), then expand to the 500-track pilot only after the initial implementation works. Tests must be runnable without downloading the full corpus; neural integration tests may be opt-in when checkpoints are not installed.

| Acceptance check | Expected outcome |
|---|---|
| Manifest validation | Duplicate IDs, invalid paths/durations and missing files are identified; missing optional tags are handled. |
| Cache alignment | Reordering metadata does not change retrieved track identity; mismatched feature/ID counts and stale configs fail clearly. |
| Search correctness | Tiny known-vector fixture returns expected order; ties stable; source track excluded; K capped; empty result handled. |
| Filters | Only eligible IDs returned, even when the highest-scoring unfiltered track is ineligible. |
| Grids | Original order is stable; random uses a fixed seed reproducibly; similarity order matches backend ranking. Raster and Hilbert place the same ordered IDs exactly once, with correct blanks and stable positions. Switching traversal does not change scores or selection. |
| Playback | Select two different tracks after a query, Hilbert traversal and page change; verify the correct audio plays, previous audio stops, and missing/unsupported audio is reported. |
| Modularity | All ordering modes and traversals use the same core functions and feature-store contract; no duplicated ranking/extraction code in UI adapters. |
| Selection and state | Selecting a tile after shuffle/filter/page navigation shows the correct ID and metadata. Representation changes cannot display stale scores. |
| Audio upload | Supported audio uses the identical extraction configuration as reference data; invalid/empty/oversized input yields a clear error and no persistent upload. |
| Cache reuse | Relaunch and browse with cached features without rerunning offline extraction; missing representation gives a rebuild instruction. |
| UI parity | For a fixed query, configuration and filters, native, Gradio and Streamlit return the same ordered IDs and scores within numeric tolerance. |
| Documentation | A clean environment can install dependencies and follow documented commands, subject to explicit dataset/model prerequisites. |

Before completion, run unit tests and a real-data smoke test, launch each interface when the environment permits, and verify all C01–C15 and prong-specific acceptance checks. If graphical execution, model weights or real audio are unavailable, clearly label the affected checks **not run / blocked**, not passed. Provide actual commands and outcomes, list remaining issues and identify which optional capabilities were deferred. No final comparative research analysis is required in this implementation phase.

## 8. Delivery sequence

Follow section 7 of the project brief, with the following small-subset-first execution plan:

1. Read the brief, assignment rubric and `lec11/`; inspect existing repository, dependencies and available audio. Create a local venv if needed. Record missing references rather than guessing.
2. Establish or reuse the shared manifest and select a small deterministic real-audio subset. Implement and test the simplest correct primary feature pipeline. Start with one verified encoder (MERT or CLAP, whichever is already available and appropriate); implement query-by-example first. Add the second encoder, audio upload and CLAP text query after the first vertical slice works.
3. Cache pilot features; validate ID alignment and exact query ranking. Implement the square tile presentation specified above.
4. Implement original, random and similarity ordering using shared functions; implement raster and Hilbert placement using the same ordered IDs. Add item selection, explicit querying and working selected-track playback. Get one complete UI working first using `lec11/` as reference.
5. Wire native Python, Gradio and Streamlit to the same backend. Verify parity and complete remaining mandatory prong-specific representations and query modes. Keep optional enhancements deferred.
6. Run tests and document actual commands, results, remaining blockers and how to launch. The immediate milestone is a working Person 1 component on a small real subset; clearly distinguish that milestone from full assignment completion.
7. Expand to 500 tracks and later the larger corpus only after the pilot is stable and the team agrees. Benchmark actual resource usage. Do not download the full corpus, implement other people's feature methods or conduct final research analysis as part of the initial task.

## 9. Source context

This specification expands the supplied `Music_Genome_Project_Brief.md` and the Visual Intelligence Studio mini-project assignment (especially sections 4–6, 8–10). Dataset, model and library links are starting points for the implementing agent; check the installed versions and official documentation before adopting API calls or downloading assets. Defaults in this document are engineering proposals, not claims of validated accuracy or measured performance.
