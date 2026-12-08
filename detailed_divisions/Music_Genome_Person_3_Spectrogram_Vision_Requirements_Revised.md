# Music Genome — Person 3: Spectrogram-Based Computer Vision

**Agent role:** Build the time–frequency image and visual similarity explorer.  
**Primary output:** Independent end-to-end native Python, Gradio and Streamlit application supporting STFT, log-Mel and CQT images, classical visual descriptors and image-based audio retrieval.  
**Out of scope:** Audio foundation model retrieval, handcrafted musical descriptor retrieval, final comparative research analyses and music generation.

## 1. Agent mandate and project context

Music Genome is a Visual Intelligence Studio mini-project investigating how different computational representations change the meaning of musical similarity. The team has three independent methodological prongs: (1) pretrained audio and audio–text embeddings, (2) handcrafted musical/acoustic descriptors, and (3) waveform-derived time–frequency images and computer vision. Your responsibility is the prong named in this document, including its complete end-to-end application. Do not implement the other students' feature pipelines or reduce your work to a backend module for a shared frontend.

Read this document as an engineering requirements specification. Implement working code, not just a design proposal. Inspect the existing repository and local data first; preserve useful existing code and conform to the common manifest if it already exists. Do not assume that a model, dataset, GPU, internet connection or optional dependency is available. Record assumptions, missing inputs, and any deviations in the README. Do not invent data or benchmark results. Do not implement the proposed final comparative research analyses, human studies, model probing or other research extensions unless separately requested. Provide the functionality and reproducible outputs needed for later analysis.

Normative language: **MUST** = required for completion; **SHOULD** = recommended default; **MAY** = optional enhancement after all mandatory acceptance checks pass.

### 1.1 Repository references and immediate implementation task

Before coding, read these files in the existing repository (resolve paths relative to the repository root):

- `visualai_MusicExplorer/Music_Genome_Project_Brief.md` — project context; follow the implementation priorities in **section 7**.
- `visualai_MusicExplorer/Visual_Intelligence_Studio_Mini_Project_Assignment_Final.pdf` — assignment rubric and mandatory deliverables.
- `lec11/` — inspect the lecture UI examples, grid layout and ordering/query code. Reuse the relevant interaction and ordering conventions where appropriate; do not invent the contents of the lecture files. If any reference is missing, report the missing path and proceed with the explicit requirements below where possible.

This revision takes precedence over earlier thumbnail, ordering and pilot instructions in the project brief. The assignment's mandatory functionality still applies. Focus on **Person 3's component only**. Start with a small real-audio subset, suggested 20–50 tracks or the existing smaller agreed subset, and get the end-to-end grid, query and playback working before expanding. Create a new local virtual environment if useful; reuse a compatible existing environment only if appropriate. Do not download the full dataset or build the other two components in this phase. Preserve the longer-term target and remaining requirements as later milestones, not prerequisites for the first working pilot.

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
| C15 | Follow the interaction conventions of `lec11/` after inspecting it, including grid selection and querying. Keep the UI compact and understandable. |

**Grid presentation:** Render the active spectrogram as the thumbnail inside each square tile; maintain aspect ratio using padding/letterboxing, rather than distorting the spectrogram. Provide compact title/artist and rank/score when applicable, with full metadata in the detail panel. Indicate the selected tile and query results consistently; truncate long labels safely and show full text in the detail panel. Keep square tiles visually consistent between Gradio, Streamlit and native Python. A scatterplot is optional and does not replace the grid.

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

## 5. Person 3: technical requirements

### 5.1 Time–frequency image generation

Transform each canonical audio excerpt into three numeric time–frequency representations. Use [librosa](https://librosa.org/doc/latest/index.html) or equivalent documented signal processing. The following settings are suggested starting defaults, to be tested and frozen in configuration. All reference and external queries must use identical parameters for the chosen representation.

| Representation ID | Transform and suggested defaults | Intended interpretation |
|---|---|---|
| `stft` | Mono 22,050 Hz, Hann window, `n_fft=2048`, `hop_length=512`; magnitude or power followed by consistent dB conversion (record which) | Linear-frequency energy pattern |
| `mel` | Same sample rate/FFT/hop; 128 Mel bins, `fmin=0`, `fmax=11025`, power followed by log/dB conversion | Perceptually motivated frequency scaling |
| `cqt` | Same sample rate; `hop_length=512`, `fmin` around C1 (32.7 Hz), 12 bins/octave, e.g. 84 bins; magnitude followed by dB conversion | Log-frequency pattern aligned approximately to musical pitches |

- Decode, downmix and resample using a documented procedure. Use one consistent time orientation (time increases left-to-right, low frequency at bottom for display); record array indexing and any vertical flip. Do not accidentally reverse image arrays at retrieval time.
- Choose and document whether centering/padding is enabled for each transform. Validate CQT hop/bins/frequency parameters and short-signal behaviour against the installed library. Exclude or flag invalid/nonfinite/silent input rather than creating misleading images. Use one fixed timeline for 30-second references; for shorter valid audio, use a documented padding/mask rule (e.g. pad waveform to 30 s with zeros after recording valid length). Do not crop or time-stretch each track independently merely to fit a thumbnail. For uploads longer than 30 seconds, use the same deterministic excerpt selection rule as the manifest.
- Choose a consistent dB reference and dynamic range for each representation. A candidate baseline is peak-relative dB within each excerpt, clipped to [-80, 0], mapped to [0,1]. It emphasises relative spectral patterns and discards absolute loudness; document this explicitly. A corpus-fixed reference is an optional alternative, not an interchangeable default. For silence, handle before logarithmic conversion. Do not apply per-image min/max rescaling after a defined dB mapping.
- Keep the numeric transform separate from visual plots. Convert the normalised numeric array to a fixed grayscale image (candidate 128 frequency rows × 256 time columns) for descriptor extraction. Use a consistent resize method with anti-aliasing, record it and preserve the aspect mapping. This compression may lose information; expose the higher-resolution native transform in the selected item's detailed view. Do not use axis ticks, labels, coloured plotting artefacts or decorative borders as image features.

### 5.2 Classical computer vision features

Implement **HOG and LBP** for each of the three time–frequency representations (six feature configurations). Use [scikit-image](https://scikit-image.org/docs/stable/) or equivalent. Candidate defaults on 128×256 grayscale feature images:

| Descriptor | Candidate configuration | Output |
|---|---|---|
| HOG | 9 orientations, pixels per cell (16,16), cells per block (2,2), L2-Hys normalisation | Fixed flattened gradient vector |
| LBP | Uniform LBP, P=8, R=1, applied to consistently quantised uint8 grayscale; use fixed histogram bins for uniform codes (P+2) | L1-normalised histogram; preferably spatial blocks, e.g. 4×4 tiles concatenated, then overall L2 normalisation for cosine |

HOG captures oriented patterns; LBP captures local texture. Preserve each descriptor separately and use consistent parameters. Quantise to uint8 before LBP to avoid floating-point comparison artefacts; specify whether histogramming is global or tiled. Normalise all vectors for cosine similarity, validate nonzero finite norm, and mark configurations that cannot represent a valid input. Feature dimension must be determined and checked at runtime. No feature should depend on rendered colour maps or plotted labels.

Baseline exact cosine similarity for unit vectors: `scores = E @ q`. Optional alternative LBP histogram distance (e.g. chi-square) must use nonnegative histogram features and be explicitly labelled. Do not compare STFT features to CQT features, or HOG to LBP, even when dimensions happen to match. A pretrained image CNN is optional after baseline completion, with a separate cache, explicit image preprocessing and checkpoint; do not silently substitute it for either mandatory descriptor.

### 5.3 Cache structure and performance

Suggested cache layout:

```text
cache/
  transforms/stft/              # numeric transform data or reproducible on-demand access
  transforms/mel/
  transforms/cqt/
  stft_hog/{features.npy,track_ids.json,spec.json}
  stft_lbp/{features.npy,track_ids.json,spec.json}
  mel_hog/{features.npy,track_ids.json,spec.json}
  mel_lbp/{features.npy,track_ids.json,spec.json}
  cqt_hog/{features.npy,track_ids.json,spec.json}
  cqt_lbp/{features.npy,track_ids.json,spec.json}
```

Store feature arrays and display thumbnails separately. Full float32 time–frequency arrays for every track and all transforms can consume significant disk space; estimate actual cache size from pilot. Use compressed per-item arrays, lower-precision display-only data, memory mapping or deterministic on-demand full-resolution transform regeneration if needed. Preserve the numeric feature-image representation or reproducible generation configuration; never extract features from the PNG with axes. Generate both HOG and LBP from a transform in one offline pass when practical. Log failed transform/descriptor pairs individually; the common corpus may have different valid IDs across configurations. Expose counts and avoid presenting missing images or descriptors as valid results.

### 5.4 Required query modes

| ID | Mode | Behaviour and acceptance condition |
|---|---|---|
| P3-Q1 | Query by example | Select an existing track's spectrogram and retrieve nearest tracks using the active transform and image descriptor. Exclude the reference track. |
| P3-Q2 | Audio upload | Apply identical waveform preprocessing, transform, image resizing and descriptor extraction to the uploaded audio. Show its spectrogram and rank valid corpus candidates. |
| P3-Q3 | Transform switch | Switch between STFT, Mel and CQT; update all relevant thumbnails/details and retrieve using the matching descriptor cache. |
| P3-Q4 | Descriptor switch | Switch between HOG and LBP for the active transform; update ranks and scores without regenerating corpus features. |

The query is based on image features derived from audio, not metadata similarity. Clearly show selected transform, descriptor and query settings. The interface should enable users to compare retrieval under different representations, but need not automatically run comparative research experiments.

### 5.5 Optional visual patch retrieval (stretch goal)

Only implement this once the six baseline configurations and the three applications are functional. A crop of a selected spectrogram cannot be compared directly to full-track HOG/LBP vectors and called motif retrieval. Build a separate patch index.

- Practical initial scope: one transform (log-Mel) and one descriptor (HOG); use a pilot subset. Select fixed time windows (e.g. 4 seconds with 2-second stride), initially spanning the full frequency range. Use fixed transform/padding/resize/feature parameters for all indexed patches and query windows. Document whether transforms are computed per window or sliced from a full-track transform; use the same method for both.
- Store `patch_id`, `track_id`, `start_s`, `end_s`, frequency bounds, configuration and feature vector. Patch time is relative to the excerpt; show source time using `excerpt_start_s`. Exclude the source patch itself and optionally its parent track.
- Allow selection by a start-time slider or equivalent deterministic controls rather than requiring a complex canvas. If adding frequency-band selection, index compatible band-limited patches or use a separately documented scale-invariant descriptor; do not pretend arbitrary crops match an incompatible index.
- Return ranked patch images and parent-track metadata with timestamps; permit inspection/playback of the corresponding local window when allowed. Document how repeated windows from one track are grouped or limited. Bound index size; no full patch-by-patch similarity matrix.
- Clearly separate patch retrieval from the required track-level grid. Do not claim retrieval proves melodic motif identity; it measures visual similarity of time–frequency patterns.

### 5.6 Interface specifics

- Main grid: directly display the active spectrogram representation for each track, inside square tiles with aspect-ratio-preserving padding and consistent colour scale across items. Show active transform and descriptor distinctly; changing descriptor does not require changing the underlying displayed spectrogram.
- Detail: enlarged spectrogram with actual time/frequency axes (linear Hz, Mel-scaled frequency or log-frequency/CQT as appropriate), colour scale and valid duration. Include a working selected-track audio player and optionally a waveform; show metadata, feature descriptor, raw similarity and rank. Use a display colormap only for rendering; the descriptor operates on the numeric grayscale feature image.
- Controls: transform selector, descriptor selector, reference/upload query mode, top-K, filters, grid mode, reset. Maintain selected item across switches when available, but clear stale scores and explicitly rerun retrieval. Provide a message if the selected item lacks the new representation.
- Optional visual patch controls only if implemented and tested. Native, Gradio and Streamlit MUST each support the four core queries and required grid functionality; optional stretch features may be restricted to a documented interface.

## 6. Person 3: component tests and acceptance criteria

| ID | Check |
|---|---|
| P3-T1 | STFT, Mel and CQT produce finite numeric arrays and consistent fixed feature-image dimensions; known tones show approximate expected frequency localisation within transform resolution. |
| P3-T2 | Time/frequency orientation, dB mapping and resizing are consistent for offline and uploaded audio; silence/short inputs are handled as documented. |
| P3-T3 | Each of six transform/descriptor combinations produces stable finite feature dimensions and appropriate normalisation; deterministic repeated extraction on the same input agrees within tolerance. |
| P3-T4 | Features extracted from numeric arrays are invariant to changing display colormap, axes, labels and thumbnail presentation. |
| P3-T5 | A query cannot access incompatible transform/descriptor cache; changing either resets stale rankings and selects the correct valid-ID universe. |
| P3-T6 | Exact similarity ranking matches independent known-vector fixture; re-encoding the same canonical audio yields equivalent feature scores within documented tolerance. |
| P3-T7 | Thumbnails switch correctly between STFT/Mel/CQT; selected enlarged plot labels match transform axes and valid duration. |
| P3-T8 | Pilot records feature and thumbnail storage sizes, extraction failures and timings for all six configurations. |
| P3-T9 (optional) | Patch index is independent of track index, uses compatible query windows and correctly reports parent IDs/timestamps; repeated or self patches obey exclusion rules. |

Suggested dependencies: librosa, soundfile, NumPy, SciPy, scikit-image, OpenCV (optional), Matplotlib, Pillow, Gradio, Streamlit, pytest. PyTorch is optional for an image-CNN extension only. CPU baseline required; avoid unnecessary deep learning dependencies for classical extraction.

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
2. Establish or reuse the shared manifest and select a small deterministic real-audio subset. Implement and test the simplest correct primary feature pipeline. Start with log-Mel + HOG, actual spectrogram thumbnails and query-by-example. Add STFT, CQT, LBP and upload queries after the first vertical slice works.
3. Cache pilot features; validate ID alignment and exact query ranking. Implement the square tile presentation specified above.
4. Implement original, random and similarity ordering using shared functions; implement raster and Hilbert placement using the same ordered IDs. Add item selection, explicit querying and working selected-track playback. Get one complete UI working first using `lec11/` as reference.
5. Wire native Python, Gradio and Streamlit to the same backend. Verify parity and complete remaining mandatory prong-specific representations and query modes. Keep optional enhancements deferred.
6. Run tests and document actual commands, results, remaining blockers and how to launch. The immediate milestone is a working Person 3 component on a small real subset; clearly distinguish that milestone from full assignment completion.
7. Expand to 500 tracks and later the larger corpus only after the pilot is stable and the team agrees. Benchmark actual resource usage. Do not download the full corpus, implement other people's feature methods or conduct final research analysis as part of the initial task.

## 9. Source context

This specification expands the supplied `Music_Genome_Project_Brief.md` and the Visual Intelligence Studio mini-project assignment (especially sections 4–6, 8–10). Dataset, model and library links are starting points for the implementing agent; check the installed versions and official documentation before adopting API calls or downloading assets. Defaults in this document are engineering proposals, not claims of validated accuracy or measured performance.
