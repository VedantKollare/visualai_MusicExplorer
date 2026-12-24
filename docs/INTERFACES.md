# Current interfaces and exploration

[Setup and launch instructions](SETUP.md) cover all three applications. Streamlit is the main application at http://127.0.0.1:8502. Native Python runs at http://127.0.0.1:8000; Gradio normally uses http://127.0.0.1:7860 (use its printed URL if another port is selected).

| Streamlit tab | Current content |
| --- | --- |
| Dataset | Catalogue provenance, artist/album concentration, genre tags and acoustic EDA |
| Querying / Exploring | A representation selector switches Spectrogram, Handcrafted and Foundation models |
| Embedding Atlas | All 15 registered spaces, UMAP/t-SNE, genre colours and point inspection |
| Similarity paths | CLAP/MERT navigation, matched random routes, crossfade previews and CLAP steering |
| Analysis | Four question-led study tabs, described below |

Querying uses a left control rail, an ordered result grid and a collapsible **Selected song and similarity** inspector below the grid. The query reference stays above the results. Spectrogram references show a time-frequency picture; handcrafted references show measured-feature fingerprints; model references show metadata and the metric. Library queries exclude the query from results. Uploaded audio reuses frozen reference preprocessing; CLAP alone supports descriptions.

**Ordering** changes the sequence: Original, seeded Random, or query Similarity. **Traversal** places that same sequence using Raster, Hilbert, Zigzag, Spiral inward or Spiral outward. Changing traversal does not change retrieval scores. Hilbert placement is a grid scan, separate from the learned representation or the Atlas projection; clipping its power-of-two square to a rectangle need not preserve adjacency at every step.

Grid layout controls set ordering, traversal, columns and **Songs shown** (8, 16, 32 or 64). The same count controls browsing page size and query result count. Collection controls filter supplied metadata/tags. Layout comparison uses the same songs, page, selection and playback with a second traversal. CSV/PNG exports remain available.

The grid's **Full screen ordered collection** control opens the full collection view with shared query/layout controls, comparison, zoom, pan and Fit. Spectrogram tiles are image-only with hover/focus metadata and playback; touch controls remain accessible. Other spaces use metadata cards. Playback follows the actual audio clock, with one shared browser player across query and collection contexts. Switching tabs stops hidden playback; selecting a result does not change the active query.

| Analysis tab | Studies |
| --- | --- |
| Which representations work best? | Genre retrieval/clustering, artist-held-out prediction and handcrafted descriptor contributions |
| Does text match the audio? | CLAP description/genre correspondence and wording contrasts |
| What survives audio edits? | Shared identity recovery, neighbour retention and genre outcomes after edits |
| Do representations complement each other? | 100-query ranking agreement, fusion, older 50-query agreement and attribute correspondence |

The 100-query ranking section has **All methods**, **Spectrogram methods** and **Handcrafted ablations** subtabs. Schema-2 saved results align 100 query IDs to 7,987 common recordings; each query ranks 7,986 candidates after self exclusion. See [protocol, intervals and result schemas](SONG_CORRELATION.md).

Native Python and Gradio provide the same essential library/upload/CLAP-description queries across all 15 spaces, weights/ranges for handcrafted matching, filters, ordering/traversal comparisons, selected/query playback and CSV/PNG exports. They use `simple_explorer.Explorer` and the shared stores/metrics/grid helpers. Streamlit additionally provides the full EDA, Atlas, navigation and analysis workspaces. Native Python uses a standard-library local HTTP server and HTML/JavaScript interface.

Stop an application with **Ctrl+C** in its terminal. Closing its browser tab does not stop the server. Optional focused Tkinter and spectrogram-only Gradio adapters remain available; the unified `native` and `gradio` runner commands are the recommended submission applications.
