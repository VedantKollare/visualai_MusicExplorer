# Dataset exploration

The first **Dataset** tab explores the active catalogue before evaluating representations. All charts are native and interactive. Metadata summaries use every usable recording. Acoustic plots read the existing handcrafted cache; no audio or model inference is required, including in SQLite mode.

| Question | Calculation | Interpretation |
| --- | --- | --- |
| Does song balance hide artist imbalance? | Per primary genre: songs, distinct nonempty artist names, distinct `(artist, album)` pairs and the largest artist's song share. Source counts and preparation losses remain in a compact table. | Equal song totals can still overrepresent a small set of creators. |
| How concentrated are artists and albums? | Artist-size bins and cumulative song share after sorting groups largest first. Curves retain exact values at at most 211 sampled ranks. | A curve above the diagonal means large groups contribute disproportionately. Album titles are paired with artist names to avoid unrelated-title collisions. |
| How often do artists span primary genres? | Jaccard overlap of the two genres' artist-name sets: intersection / union. Hover includes both counts. Self-comparisons are blank; colour scales to the largest observed between-genre overlap. | Measures creator overlap, not acoustic similarity. Repeated names can connect genre populations. |
| What do secondary genre tags reveal? | Twelve most frequent supplied secondary tags; prevalence within each primary genre uses every song in that genre as denominator. Tags are deduplicated per song. | Categories contain overlapping substyles. Row percentages need not sum to 100%. |
| How do acoustic properties vary? | Raw tempo, onset rate, spectral centroid, mean RMS, within-excerpt RMS dB range and local chroma repetition. Show median, quartiles and 10th–90th percentiles by genre. | Read overlap as well as median differences. Finite values are used without imputation or normalization. Counts are in hover text. |
| Which measurements move together? | Pairwise Spearman correlations on all finite pairs; each cell includes its pair count. | Describes monotonic association, which may include genre-composition effects. No causal claim. |
| What do individual measurements look like together? | Interactive scatterplot of a fixed random display sample of at most 2,000 songs, seed 42. Nonfinite pairs are omitted after drawing the sample. | Supports inspection of overlap and outliers; the six genre summaries and correlations still use all available rows. |

Exact artist strings are metadata proxies for identity. Different spellings and collaborations can split performers, while identical names can merge them. An artist–album pair can split compilation albums. These summaries do not estimate the number of verified musicians or releases.

Tempo is an algorithmic estimate and can have half/double-rate ambiguity. RMS amplitude is not calibrated perceptual loudness. Local repetition averages chroma-block cosines over the existing extractor's short lag range; it does not describe the full song's structure. Excerpts are at most 30 seconds. Genre distributions are descriptive, not significance tests.

Preparation losses, excerpt durations, missing annotations and exact source licence strings remain in a collapsed audit section. Additional representation-extraction failures are separate from catalogue preparation. Metadata and raw acoustic measurements can be downloaded as CSV.

Code is split into `analysis/dataset/metrics.py` (pure summaries), `charts.py` (native charts), `acoustics.py` (validated shared-cache loading) and `ui.py` (section layout). `tests/test_dataset_eda.py` checks denominators, name grouping, annotation deduplication, cumulative counts and finite-value handling.

Run `.venv/bin/python scripts/check_dataset.py` against the running Streamlit app to check chart rendering and scatter controls. Browser snapshots go to the ignored `.cache/dataset-validation/` directory.
