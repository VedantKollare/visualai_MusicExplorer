# CLAP Embedding Atlas

The dedicated **Embedding Atlas** tab uses [Apple's official Streamlit component](https://apple.github.io/embedding-atlas/streamlit.html). It plots the existing 7,988 CLAP audio vectors rather than re-encoding titles or other metadata. Switch between UMAP and t-SNE; pan/zoom to inspect the map and click a dot to pin its square metadata thumbnail and Play/Pause control. Search and colour controls belong to the Atlas component. Changing tabs stops hidden playback.

## Prepare and run

Install `requirements.txt`, build the common CLAP feature store, then run:

```bash
.venv/bin/python scripts/prepare_atlas.py
.venv/bin/python scripts/fma.py serve
```

Open http://127.0.0.1:8502 and choose **Embedding Atlas**. The default full-catalog layouts are already cached locally: UMAP took 88.38 seconds and t-SNE 18.40 seconds on this machine, excluding model extraction. Reopening reuses coordinates. The UI exposes seed, UMAP neighbors/minimum distance and t-SNE perplexity; new settings require an explicit computation. Preparing layouts does not start Streamlit.

The tested component is pinned to `embedding-atlas==0.20.0`, compatible with the foundation model stack's Transformers 4 and existing Gradio interface. It uses an empty labels list and native image/audio column renderers. Keep the dependency constraints together; a blind Atlas upgrade can pull incompatible model/UI dependencies. The current default map is unlabelled, with source genre available as a colour field. WebGL provides a fallback where WebGPU is unavailable.

## Modules and data

- `music_genome/projections.py`: fits coordinates to the real feature matrix, saves stable IDs and exact source/vector fingerprints, model revision, seed, method, parameters and dependency versions. Loads reject mismatches and align by ID. Retrieval always uses the original 512-dimensional vectors, independently of the map.
- `music_genome/atlas_media.py`: a loopback-only server owned by the Streamlit process, serving catalog-ID routes for lazy PNG cards and original MP3 audio. Audio supports byte ranges and bounded streaming; neither 8,000 audio blobs nor thumbnails are embedded in the dataframe. Stopping Streamlit stops the media service too.
- `music_genome/ui/atlas.py`: thin controls, shared feature loading and the official component. Inactive views do not perform projection or media work.
- `scripts/prepare_atlas.py`: offline layout preparation for both methods.
- `scripts/check_atlas.py`: real-browser dot selection, stable-ID thumbnail/audio matching, playback clock, pause/resume and tab checks. The full-catalog check passed for UMAP and t-SNE with zero page errors. Evidence goes to `cache/fma_small/atlas_validation.json` and `docs/images/embedding_atlas.png`.

The loopback media URLs support the current local desktop setup. A remotely hosted deployment needs same-origin media routing; do not expose the loopback service as a general file server. Atlas's native audio control shares one active recording inside its component; the foundation view retains the existing shared grid/query controller. The inactive iframe is removed on tab changes.

## Collaborator integration

**Querying / Exploring** owns the representation subtabs. Person 2 implements `ui/handcrafted.py`; Person 3 implements `ui/spectrogram.py` with spectrogram thumbnails. Both expose `render(explorer, dataset_status)`, share IDs and the existing ordering/query/playback functions, and use their own widget prefixes. See [branch and modularity requirements](../COLLABORATOR_NOTES.md).

**Embedding EDA** remains a placeholder in `ui/eda.py`. Atlas is currently Streamlit-only. Stop every local Streamlit job using `.venv/bin/python scripts/stop_streamlit.py`; use Ctrl+C to stop one foreground server.
