# Spearman agreement across all 15 methods

In Streamlit, open **Analysis → Do representations complement each other? → Spearman correlation · 100 query songs**. Three subtabs separate the comparisons:

- **All methods:** six representatives initially (CLAP, MERT, Handcrafted and the three PCA spectrogram spaces); any of the 15 methods can be selected.
- **Spectrogram methods:** all twelve transform/descriptor variants, using the same study results.
- **Handcrafted ablations:** the full six-group metric and six leave-one-group-out variants.

Select methods to compare; hover over cells for means and 95% intervals. Download the JSON for exact query IDs, per-query values and feature provenance. Rendering uses saved measurements and does not load models or feature matrices, including in audio-free mode.

The study samples **100 query songs** without replacement from the **7,987 common recordings**, stratified across eight primary genres (12 or 13 queries each), with seed 42. Each query ranks the same **7,986 other recordings** in every method. The query itself is excluded; same-artist recordings remain eligible.

All fifteen spaces are included: CLAP, MERT, Handcrafted and STFT/Mel/CQT × HOG/LBP/pooled pixels/PCA. Learned and spectrogram vectors use raw cosine before CSLS. Handcrafted uses the negative equal-weight calibrated group distance, so higher scores indicate closer recordings in every method. Sample/candidate rows are explicitly aligned by stable track IDs. Frozen reference preprocessing and PCA models are reused.

For each method pair and query, Spearman correlates the full candidate score ranks, assigning average ranks to ties. The heatmap averages those **100 per-query correlations**. It is not the correlation of distances among only 100 songs, and is not a genre accuracy measure. There are 105 unique pairs among the fifteen representations, plus 21 comparisons among the seven handcrafted variants. Diagonal values are one by identity.

Intervals use 1,000 bootstrap resamples of query songs (seed 42), with the candidate gallery fixed. They describe query variation in this collection, not uncertainty from changing artists, datasets or model training. No independent-candidate p-values are reported.

| Method pair | Mean Spearman | 95% query-bootstrap interval |
| --- | ---: | --- |
| STFT/PCA – Mel/PCA | 0.853 | [0.814, 0.892] |
| CLAP – MERT | 0.273 | [0.236, 0.306] |
| CLAP – Handcrafted | 0.382 | [0.353, 0.408] |
| STFT pooled pixels – Mel pooled pixels | 0.929 | [0.922, 0.935] |

For handcrafted ablation, each variant removes one group, preserves the frozen imputation/scaling and calibration, and renormalizes equal weights over the five retained groups. It uses exactly the same query IDs, candidate IDs and self exclusion. No feature scaling or group calibration is refitted after removal.

| Removed group | Correlation with all six groups | 95% query-bootstrap interval |
| --- | ---: | --- |
| Rhythm | 0.941 | [0.936, 0.945] |
| Harmony | 0.987 | [0.986, 0.987] |
| Timbre | 0.988 | [0.987, 0.988] |
| Dynamics | 0.937 | [0.933, 0.942] |
| Texture | 0.980 | [0.979, 0.981] |
| Repetition | 0.913 | [0.907, 0.918] |

Removing repetition changes the full ranking most. This does not contradict the earlier genre-retrieval ablation: a group can substantially reorder candidates without increasing the proportion of same-genre neighbours. Ranking sensitivity and genre usefulness are different outcomes.

STFT pooled pixels versus Mel pooled pixels has the highest mean correlation among the fifteen original representations. Similar full rankings can still return different first-ten results. This is a new protocol/sample alongside the older five-space, 50-query agreement/attribute study and the separately evaluated fusion results; their numbers should not be substituted for one another.

With all feature caches prepared, reproduce from the repository root:

```bash
.venv/bin/python scripts/prepare_song_correlation.py
.venv/bin/python -m pytest -q tests/test_song_correlation.py tests/test_meta.py
```

The saved result is [song_correlation_results.json](../music_genome/analysis/meta/song_correlation_results.json). It records catalogue/query IDs, genre counts, manifest identity, feature configurations, aligned-matrix SHA-256 hashes, all per-query correlations and their summaries. To change the sample reproducibly, pass `--seed`; this overwrites the saved study and requires updating any report numbers quoting it.
