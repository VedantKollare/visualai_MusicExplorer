# Lecture-inspired exploration controls

All three application formats use these controls with the common FMA catalog and model caches. Streamlit exposes them under Querying / Exploring → Foundation models. Embedding Atlas offers all fifteen representations through its separate projection view.

| Reference | Music Genome feature |
| --- | --- |
| `lec9/05_caltech_visual_explorer.py` | Browse a tag category, select a song, inspect its metadata and play its excerpt |
| `lec9/06_caltech_grid_visualizer.py` | Tag dropdown with track counts; adjustable 8/16/32/64 tracks per page |
| `lec10/Coding_Demo_02/dataset_explorer.py` | Category browsing with a collection count |
| `lec10/Coding_Demo_03/scanning_patterns.py` | Zigzag, spiral inward and spiral outward alongside raster and Hilbert |
| `lec10/Coding_Demo_04/pattern_explorer.py` | Compare the same ordering under two traversals; export a page PNG and ranked CSV |

**Browse by tag:** choose Genre, Instrument or Mood, then a tag. Counts refer to the whole library, with each track counted once per tag. The tag matches exactly; the text metadata filter can narrow it further. Multi-label tracks can belong to several categories. Tag filtering also applies to query results.

**Grid size and navigation:** choose how many tracks to display per page and move with Previous/Next. Change columns independently. Shuffle again increments the reproducible seed and switches to random ordering while retaining the active query, selection and filters.

**Layout experiments:** choose among five traversals, enable the numbered scan path, and optionally show a second layout beside the first. Both grids share the exact ordered IDs, page, query scores and selection. In Streamlit, click either grid's tiles to play/pause; use ■ on the tile to stop and rewind. The shared browser audio controller keeps playback on the selected tile. Path numbers describe placement positions within the visible page; Streamlit scores appear in the collapsible Selected song and similarity inspector below the grid. Native/Gradio retain their score footers. A clipped Hilbert traversal can jump in a rectangle.

**Downloads:** PNG contains the visible primary metadata canvas, including any scan overlay/highlights; interactive playback buttons are browser controls and are not included in the PNG. CSV contains the entire current filtered collection, or all top-K results when similarity order is active, including later pages. It records stable IDs, metadata, model, query type, licence, and actual retrieval rank/score where available. Without an active query, score/rank cells are empty. Original/random views retain all filtered tracks; only the retrieved top-K tracks have scores. Audio is not exported.

`Explorer.collection`, `Explorer.comparison`, `scanning_cells` and `render_grid` provide one shared pipeline. Export functions live in `music_genome/exports.py`. These controls do not alter model embeddings or recompute corpus features.

![Actual CLAP neighbours in two traversals](images/fma_small_hilbert_grid.png)
