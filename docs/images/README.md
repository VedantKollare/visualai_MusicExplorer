# UI evidence

FMA screenshots show metadata cards, query-reference playback and the CLAP map. Cards contain titles, artists and source genre metadata; images do not embed audio. `embedding_atlas.png` is captured by the actual browser integration check.

Metadata comes from [FMA](https://github.com/mdeff/fma), licensed CC BY 4.0. Original audio remains local with track-specific licences. The map uses [Apple Embedding Atlas](https://apple.github.io/embedding-atlas/streamlit.html), released under MIT.

`handcrafted_query.png` shows the active query fingerprint and result grid from the full catalog. `handcrafted_atlas.png` shows the selected Handcrafted representation with the same lazy point thumbnail/audio controls as CLAP. Both are real Chromium screenshots.

`stft_explorer.png` shows the full-catalog STFT view in the shared Streamlit shell, with spectrogram thumbnails and tile playback. It is captured by `scripts/check_spectrogram_ui.py`.

`stft_pca_query.png` shows the current STFT + PCA view with a visible library-query spectrogram above the results. It is captured by the live Chromium check in `scripts/check_spectrogram_ui.py`; the query picture is checked against the cached numerical image independently of the selected result.

`spectrogram_workspace.png`, `foundation_models_workspace.png` and `handcrafted_workspace.png` show the three fullscreen panel workspaces with query inputs collapsed and Spiral outward selected. `scripts/check_workspace.py` checks the actual browser fullscreen state, menu interaction, hover/focus playback and retained query before capture.

`mert_atlas.png`, `stft_pca_atlas.png`, `mel_pca_atlas.png` and `cqt_pca_atlas.png` show the additional UMAP representations and selected-point media. The spectrogram thumbnails are image-only and checked against the selected transform's cached pixels. The same browser run also checks their t-SNE maps.

`clap_language_analysis.png` and `mert_analysis.png` show the current foundation studies. `clap_listening_lab.png` shows vector-path diagnostics, a real crossfaded source-audio preview, and CLAP text-direction steering. These are captured by `scripts/check_analysis.py`, which also verifies actual WAV playback and MERT’s language-tab removal.

`listening_comparison.png` shows the vector-guided and seeded random crossfade players side by side. Playback tests verify the cursor, both active song cards and 50/50 gains during a real overlap, seek behavior and automatic pause of the other comparison player.

`spectrogram_query.gif` is a silent recording of the real Streamlit STFT/PCA library-query workflow: choosing Food (AWOL, FMA track 2), finding neighbours and inspecting a tile. It contains interface screenshots and derived spectrograms, with no audio. Reproduce it with `scripts/record_spectrogram_demo.py` while the main app runs on port 8502.

`spectrogram_query_report.png`, `handcrafted_query_report.png` and `foundation_models_query_report.png` show the current three query views for the same library song, Roy by JBlanked (`fma_155066`). The corresponding query representation and result-grid captures are placed side by side in the [repository report](../report/sound_atlas_report.pdf). The capture utility is retained with the separate local submission materials; it also checks the three agreement subtabs. The screenshots contain no audio.

`genre_findings.png` is Figure 4 from the final report: the common 1,500-song precision@10 comparison alongside the separate handcrafted precision@7 study. `navigation_findings.png` is report Figure 3: guided and seed-42 random CLAP routes scored against the same four-song targets. These are unchanged copies of the report figures; their measurements and provenance remain with the local report build materials.
