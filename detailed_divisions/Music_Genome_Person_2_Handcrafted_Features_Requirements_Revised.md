# Music Genome — Person 2: Handcrafted Musical Feature Retrieval

**Agent role:** Build the interpretable acoustic and musical descriptor explorer.  
**Primary output:** Independent end-to-end native Python, Gradio and Streamlit application with grouped descriptors, configurable weighted similarity and attribute queries.  
**Out of scope:** Foundation model retrieval, image-feature similarity on spectrograms, final comparative research analyses and music generation.

## 1. Agent mandate and project context

Music Genome is a Visual Intelligence Studio mini-project investigating how different computational representations change the meaning of musical similarity. The team has three independent methodological prongs: (1) pretrained audio and audio–text embeddings, (2) handcrafted musical/acoustic descriptors, and (3) waveform-derived time–frequency images and computer vision. Your responsibility is the prong named in this document, including its complete end-to-end application. Do not implement the other students' feature pipelines or reduce your work to a backend module for a shared frontend.

Read this document as an engineering requirements specification. Implement working code, not just a design proposal. Inspect the existing repository and local data first; preserve useful existing code and conform to the common manifest if it already exists. Do not assume that a model, dataset, GPU, internet connection or optional dependency is available. Record assumptions, missing inputs, and any deviations in the README. Do not invent data or benchmark results. Do not implement the proposed final comparative research analyses, human studies, model probing or other research extensions unless separately requested. Provide the functionality and reproducible outputs needed for later analysis.

Normative language: **MUST** = required for completion; **SHOULD** = recommended default; **MAY** = optional enhancement after all mandatory acceptance checks pass.

### 1.1 Repository references and immediate implementation task

Before coding, read these files in the existing repository (resolve paths relative to the repository root):

- `visualai_MusicExplorer/Music_Genome_Project_Brief.md` — project context; follow the implementation priorities in **section 7**.
- `visualai_MusicExplorer/Visual_Intelligence_Studio_Mini_Project_Assignment_Final.pdf` — assignment rubric and mandatory deliverables.
- `lec11/` — inspect the lecture UI examples, grid layout and ordering/query code. Reuse the relevant interaction and ordering conventions where appropriate; do not invent the contents of the lecture files. If any reference is missing, report the missing path and proceed with the explicit requirements below where possible.

This revision takes precedence over earlier thumbnail, ordering and pilot instructions in the project brief. The assignment's mandatory functionality still applies. Focus on **Person 2's component only**. Start with a small real-audio subset, suggested 20–50 tracks or the existing smaller agreed subset, and get the end-to-end grid, query and playback working before expanding. Create a new local virtual environment if useful; reuse a compatible existing environment only if appropriate. Do not download the full dataset or build the other two components in this phase. Preserve the longer-term target and remaining requirements as later milestones, not prerequisites for the first working pilot.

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

## 5. Person 2: technical requirements

### 5.1 Signal processing defaults

Implement the baseline using [librosa](https://librosa.org/doc/latest/index.html), NumPy and SciPy. Extract descriptors directly from the waveform or numeric intermediate transforms; do not use pretrained model embeddings or image descriptors as the retrieval representation. Candidate reproducible configuration (confirm on pilot, record and freeze before full extraction):

```yaml
sample_rate: 22050
mono: true
n_fft: 2048
hop_length: 512
n_mfcc: 20
n_chroma: 12
n_mels: 128
```

Preserve amplitude information for dynamics; do not peak-normalise every track. Use consistent decoder amplitude convention; RMS reflects recording level, not calibrated perceived loudness. Use the actual valid duration for temporal statistics. For very short inputs or unavailable estimators, explicitly mark missingness; do not silently turn missing tempo/key estimates into zero. Define a minimum valid duration for the extractor and record failures. Use padding only when required by individual transforms and document its effect.

### 5.2 Required feature groups

Use named, stable feature columns. The following are required baseline descriptors unless a documented extraction failure prevents them. For frame-level descriptors, use temporal mean and population standard deviation by dimension unless otherwise stated. Record exact definitions and units.

| Group | Required descriptors | Aggregation / notes |
|---|---|---|
| Rhythm | Estimated tempo (BPM), onset rate (onsets/s), onset strength, tempogram summary | Tempo is an estimate; tempogram may use a documented fixed lag-bin summary; handle unestimated tempo. |
| Harmony | 12-bin chroma, 6-dimensional Tonnetz | Mean/std per bin; use consistent chroma extraction and Tonnetz input; do not call these chord or key labels. |
| Timbre | 20 MFCCs, spectral centroid, bandwidth, rolloff | Mean/std; use consistent FFT and frequency settings; spectral frequencies in Hz. |
| Dynamics | RMS energy | Mean/std and optionally percentile range; avoid falsely treating recording gain as expressive dynamics alone. |
| Texture | Spectral contrast, zero-crossing rate | Mean/std by band or scalar; validate spectral contrast bands for chosen sample rate. |
| Local repetition | Chroma-based recurrence/self-similarity summary | Compute frame or downsampled/beat-synchronous chroma similarity; use a fixed lag range, excluding self-diagonal, and a documented mean/peak or recurrence-rate summary. Do not infer whole-song form from 30 s. |

For local repetition, a tractable baseline is downsampled chroma (e.g. 0.25-second averages, L2-normalised per time step), mean cosine similarity for lags 1–L, and maximum/mean of the lag profile. Choose L and short-clip handling explicitly. Optional descriptors such as harmonic/percussive energy ratio or tempo confidence may be added if reliable; avoid unnecessary redundancy. Save a feature dictionary describing name, group, formula/library call, units, aggregation, shape and missingness handling.

### 5.3 Feature preprocessing and weighted distance

Save raw descriptors in `features_raw.npy` or a named table for display/attribute filters. Fit reference-corpus preprocessing once and freeze it for online queries. A recommended baseline:

1. Validate finite values; keep missingness masks. For occasional missing scalar features, fit medians using valid reference values and impute using those values; drop all-missing columns with a logged reason. Reject a track/query with unusable group coverage (set an explicit policy, e.g. no valid descriptors in an enabled group). Do not silently treat missing values as evidence of similarity.
2. Apply documented transforms to highly skewed strictly nonnegative descriptors where needed, then standardise each feature using reference mean/std. Constant features must not divide by zero; remove them or assign a safe scale and record the decision. Do not refit scalers for uploads, filters or slider changes.
3. Split the scaled vector into named groups. Baseline group distance is RMS Euclidean distance:

   `d_g(q,x) = sqrt(mean((z_q[g] - z_x[g])**2))`

   RMS limits automatic domination by a larger number of coordinates. Additionally estimate a typical distance `s_g` (e.g. median positive RMS distance over a deterministic random sample of reference pairs) per group to calibrate relative scales. Use a safe positive fallback for degenerate groups, documenting the policy. Cache the sample seed and fitted values.
4. Calculate weighted distance: `D(q,x) = sum((w_g / sum(w)) * d_g(q,x) / s_g)` with finite nonnegative weights, at least one positive enabled group. Equal group weights are the default. Smaller distance ranks first. Zero-weight groups do not contribute. If a group is unavailable, disable it explicitly rather than silently changing weights.
5. Expose an optional unweighted cosine baseline on the standardised full vector if desired; document its behaviour on zero vectors. The required weighted query uses the group distance above, not a cosine score mislabeled as weighted Euclidean.

Keep raw feature names/order, fitted imputation/transforms/scaler, group index mapping, calibration scales, and default weights in the cache specification. Use safe serialisation (JSON/NPZ). For each ranked result optionally return each group's distance and weighted contribution. Use vectorised computation; no dense track-by-track distance matrix is required.

### 5.4 Required query modes

| ID | Mode | Behaviour and acceptance condition |
|---|---|---|
| P2-Q1 | Query by example | Select a reference track and rank candidates using grouped distance; exclude reference ID. |
| P2-Q2 | Weighted similarity | Six nonnegative sliders or equivalent controls for rhythm, harmony, timbre, dynamics, texture and local repetition; update rankings on explicit apply (or debounced UI), display normalised effective weights and reject all-zero input. |
| P2-Q3 | Attribute query | Numeric range/threshold query using raw measured descriptors, at minimum BPM and RMS or another well-defined metric; combine with metadata filters. Return matching tracks, ordered by a documented criterion (e.g. distance to target if a target is supplied, otherwise stable ID). Label filter-only results distinctly from similarity results. |
| P2-Q4 | Audio upload | Extract raw descriptors, apply frozen preprocessing and perform weighted retrieval in the same feature space. Show valid group coverage and any imputation warning. |

For example, select a reference and increase rhythm weight while reducing timbre weight; find tracks in a 100–120 BPM range; or retrieve tracks with similar harmony irrespective of tempo. If implementing user-entered target values (rather than range filters), rank only on the explicitly specified attributes, using fitted scales; never fill unspecified targets with arbitrary defaults. Do not claim that a tempo value is exact or that acoustic descriptors are objective measures of mood.

### 5.5 Visual representation and explanations

- Main grid: square metadata tiles only. Display the grouped feature fingerprint heatmap in the detail panel, with fixed column ordering, group separators and a global colour scale (candidate: standardised values clipped to ±3 only for display, not search). Include a legend and indicate imputed/missing raw values.
- Item detail: raw musical descriptors with units, group-level summaries, enlarged fingerprint, metadata, selected-track audio player, and query-specific group distance contributions. Optional waveform/chromagram adds interpretability but does not substitute for the feature fingerprint.
- Retrieval explanation: show top contributing/matching dimensions with raw reference/candidate values and weighted distances. Avoid arbitrary causal statements about why a track sounds similar. A zero-weight group must show zero contribution.
- All three interfaces expose feature weights, attribute range queries, audio uploads and reference retrieval; changing weights recomputes ranking from cached vectors, not from raw audio. Keep active weights visible with query state and export them with results.

Suggested cache:

```text
cache/handcrafted_v1/
  features.npy          # scaled/imputed matrix
  features_raw.npy      # original values; NaN allowed only in raw cache
  missing_mask.npy
  track_ids.json
  feature_names.json
  group_spec.json       # group indices, default weights, calibration
  preprocessing.json    # fitted transforms, imputation and scaling
  spec.json
  # No image thumbnail cache required for metadata tiles.
```

Optional after completion: additional fingerprint views, global neighbourhood map, reusable user weight presets. Graph-based journeys/community detection and final genre analyses remain out of scope for this requirements phase.

## 6. Person 2: component tests and acceptance criteria

| ID | Check |
|---|---|
| P2-T1 | Known sine/pulse fixtures produce finite descriptors with expected approximate frequency/onset behaviour; silence and short clips are handled explicitly. |
| P2-T2 | Feature order, dimensions and units are identical for corpus and upload extraction; raw and scaled arrays align with IDs. |
| P2-T3 | Preprocessing fitted once and reused; constant/missing columns do not create NaN/inf in retrieval; missingness is logged and visible. |
| P2-T4 | Group RMS/calibrated distances and weighted sum match hand-calculated fixture values; rescaling all positive weights by the same factor preserves ranking. |
| P2-T5 | All-zero/negative/nonfinite weights rejected; a zero-weight group makes no contribution; changing only one enabled group can change ranking on a controlled fixture. |
| P2-T6 | Attribute ranges filter on raw values in correct units; missing values do not match numeric conditions; unspecified fields are not implicitly constrained. |
| P2-T7 | Identical reference and uploaded canonical audio produce equivalent descriptors and rankings (account for reference exclusion). |
| P2-T8 | Fingerprint colours and group order remain consistent across tracks; explanations sum to the reported distance within tolerance. |

Suggested dependencies: librosa, soundfile, NumPy, SciPy, Pandas, scikit-learn, Matplotlib, Pillow, Gradio, Streamlit, pytest. No GPU or model checkpoints required for the baseline. Measure and record feature extraction and search time before scaling.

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
2. Establish or reuse the shared manifest and select a small deterministic real-audio subset. Implement and test the simplest correct primary feature pipeline. Start with a small set of stable descriptors and query-by-example. Add all six feature groups, adjustable weights, attribute filtering and uploaded audio after the first vertical slice works.
3. Cache pilot features; validate ID alignment and exact query ranking. Implement the square tile presentation specified above.
4. Implement original, random and similarity ordering using shared functions; implement raster and Hilbert placement using the same ordered IDs. Add item selection, explicit querying and working selected-track playback. Get one complete UI working first using `lec11/` as reference.
5. Wire native Python, Gradio and Streamlit to the same backend. Verify parity and complete remaining mandatory prong-specific representations and query modes. Keep optional enhancements deferred.
6. Run tests and document actual commands, results, remaining blockers and how to launch. The immediate milestone is a working Person 2 component on a small real subset; clearly distinguish that milestone from full assignment completion.
7. Expand to 500 tracks and later the larger corpus only after the pilot is stable and the team agrees. Benchmark actual resource usage. Do not download the full corpus, implement other people's feature methods or conduct final research analysis as part of the initial task.

## 9. Source context

This specification expands the supplied `Music_Genome_Project_Brief.md` and the Visual Intelligence Studio mini-project assignment (especially sections 4–6, 8–10). Dataset, model and library links are starting points for the implementing agent; check the installed versions and official documentation before adopting API calls or downloading assets. Defaults in this document are engineering proposals, not claims of validated accuracy or measured performance.
