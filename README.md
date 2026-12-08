# Music Genome — Person 1

Explore **7,988 usable FMA Small songs** from 8,000 verified downloaded originals. CLAP and MERT caches are complete. The default dataset is `data/fma_small`, with features in `cache/fma_small`; the earlier 32-song FMA pilot stays separate.

## Setup and download

Use Python 3.12 and run from this directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_fma.py
python prepare_fma.py
python scripts/fma.py extract --model CLAP
python scripts/fma.py extract --model MERT
python scripts/prepare_atlas.py
python scripts/fma.py serve
```

Open http://127.0.0.1:8502. Existing downloads and matching feature/projection caches are reused. The offline FMA runner expects the pinned model checkpoints in `cache/huggingface`; first-time model acquisition can use `python extract_features.py --model CLAP` and `--model MERT` with network access. See [download, storage, provenance and exclusions](docs/FMA_DOWNLOAD.md). For the tested package snapshot use `requirements-lock.txt`.

## Stop Streamlit / free the port

Press **Ctrl+C** in its terminal. Closing a browser tab does not stop the server. To stop all local Streamlit servers:

```bash
.venv/bin/python scripts/stop_streamlit.py
```

To stop just one port on macOS:

```bash
lsof -nP -iTCP:8502 -sTCP:LISTEN
kill -TERM <PID>
```

Replace `<PID>` with the listed process ID. No server is intended to remain running after development checks.

## Interface

- **Querying / Exploring → Foundation models:** existing CLAP/MERT search by library song or uploaded clip, plus CLAP descriptions. Play/pause the query reference beside its input. Click metadata tiles to play, pause or stop without scrolling; similarity appears beside the canvas. Original/random/similarity order shares the same raster, Hilbert, zigzag and spiral grid functions. Filtering, pagination, comparison, scan paths and CSV/PNG exports remain available.
- **Querying / Exploring → Handcrafted:** Person 2's placeholder and integration point.
- **Querying / Exploring → Spectrogram:** Person 3's STFT/Mel/CQT spectrogram tiles with HOG or LBP retrieval, library-song and upload queries and enlarged plots with real axes. Build its caches with `python scripts/fma.py spectro-extract`; Gradio and native versions run with `spectro-gradio` and `spectro-native`. See [Person 3 spectrogram notes](docs/SPECTROGRAM.md).
- **Embedding Atlas:** Apple's official Streamlit component over the existing CLAP vectors, with cached UMAP and t-SNE layouts. Click dots for square metadata thumbnails and audio controls; pan and zoom the map. [Atlas setup and design](docs/EMBEDDING_ATLAS.md).
- **Embedding EDA:** placeholder for future embedding analysis.

Inactive tabs skip their expensive work. Tab changes stop hidden playback while retaining the query state. Atlas is currently implemented only in Streamlit. Native (`python scripts/fma.py native`) and Gradio (`python scripts/fma.py gradio`) retain the foundation interface because the assignment requires all three formats.

Raw cosine is not a confidence percentage. MERT's different-song median on this corpus is about 0.816. See [similarity diagnostics](docs/SIMILARITY_DIAGNOSTIC.md); high raw values alone do not establish a bug or meaningful similarity. Retrieval continues to use the original feature vectors, independently of the 2D map.

## Shared modules and collaboration

All collaborators must work on feature branches and contribute their own representation through its assigned subtab. Read [COLLABORATOR_NOTES.md](COLLABORATOR_NOTES.md) and [the project brief](Music_Genome_Project_Brief.md). Share the manifest, audio preparation, cache validation, cosine ranking, ordering, traversal, click mapping and query-preview/playback functions. Every ordering method must use this cohesive pipeline.

| Module | Responsibility |
| --- | --- |
| `scripts/download_fma.py`, `prepare_fma.py` | Verified downloads, usable manifest and complete inventory |
| `music_genome/dataset.py`, `audio.py` | Stable IDs, metadata and common audio preprocessing |
| `music_genome/encoders.py`, `features.py` | Pinned model adapters and validated feature caches |
| `music_genome/similarity.py`, `explorer.py` | Ranking and shared query/selection state |
| `music_genome/grid.py`, `exports.py` | Canvas traversal, hit mapping and exports |
| `music_genome/playback.py`, `tile_player.py`, `tile_player_assets/` | Shared reference previews and browser playback |
| `app_streamlit.py`, `music_genome/ui/` | Lazy tab shell and independent representation views |
| `music_genome/projections.py`, `atlas_media.py` | CLAP projection caches and lazy Atlas media |

Audio, model weights, feature caches and generated projection files stay local and gitignored. Metadata is CC BY 4.0; preserve each track's supplied licence. [Official FMA source](https://github.com/mdeff/fma).

## Validation

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m pip check
.venv/bin/python scripts/fma.py validate --models CLAP MERT
# Browser checks require a temporary running Streamlit server and Playwright Chromium.
.venv/bin/python scripts/fma.py browser --queries
.venv/bin/python scripts/check_atlas.py
```

See [validation scope](docs/VALIDATION.md), [representation details](docs/FEATURES.md), [interface contracts](docs/INTERFACES.md), and [lecture UI experiments](docs/UI_EXPERIMENTS.md). These checks establish functioning mechanics, not perceptual retrieval quality. Individual reports, evaluation and showcase submissions remain each collaborator's responsibility.
