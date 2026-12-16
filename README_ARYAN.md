# Aryan — Handcrafted musical descriptors

Each recording becomes 115 measured audio descriptors. Six independently weighted groups make retrieval interpretable.

| Group | Measurements | Dimensions |
| --- | --- | ---: |
| Rhythm | Tempo, onset density/strength, tempogram summaries | 12 |
| Harmony | Chroma and Tonnetz means/variation | 36 |
| Timbre | MFCCs and spectral shape | 46 |
| Dynamics | RMS level/variation and dB range | 3 |
| Texture | Spectral contrast and zero-crossing rate | 16 |
| Repetition | Lagged chroma-similarity summaries | 2 |

Extraction uses the first up to 30 seconds, mono at 22.05 kHz. Unavailable estimates remain NaN in the raw table. Reference preprocessing median-imputes missing values, applies declared log transforms, and standardizes each column. Uploads reuse these frozen parameters.

For group g, distance is the RMS difference of standardized features divided by the stored group calibration scale. The final distance averages these values with nonnegative weights normalized to sum to one. Smaller values rank first. Raw attribute filters constrain eligible recordings before retrieval.

## Representation and files

`cache/fma_small/handcrafted_v1/` stores `features_raw.npy`, standardized `features.npy`, `missing_mask.npy`, stable `track_ids.json`, feature/group definitions, extractor configuration and frozen `preprocessing.json`. Rows cover 7,988 usable recordings.

| Files | Purpose |
| --- | --- |
| `music_genome/handcrafted.py` | Descriptor extraction, frozen preprocessing, weighting and filtering |
| `music_genome/ui/handcrafted.py` | Library/upload queries, group weights, raw ranges and fingerprints |
| `music_genome/ui/handcrafted_representation.py`, `handcrafted_visuals.py` | Expandable method explanation, interactive 115-cell query/result fingerprints and group contributions |
| `music_genome/analysis/handcrafted/` | Single-group retrieval, ablation and genre distributions |
| `music_genome/analysis/comparison/` | Shared-ID representation comparison |
| `scripts/handcrafted.py`, `tests/test_handcrafted*.py` | Extraction, validation and regression checks |

The base descriptor method and ablation are Aryan's. Tejas added shared full-catalog/UI integration and query fingerprints. All methods reuse the common manifest, ordering, traversal and playback adapters. See [attribution](CONTRIBUTIONS.md).

## Reproduce

```bash
.venv/bin/python scripts/handcrafted.py extract --workers 4
.venv/bin/python scripts/handcrafted.py validate
.venv/bin/python scripts/fma.py serve
```

Open **Querying / Exploring → Handcrafted**. Open **How the handcrafted representation works** for the descriptor groups, frozen preprocessing and distance equation. Query/result fingerprints use six interactive bands: hover shows the descriptor, raw units, actual standardized value and imputation status. Colours clip to ±3 for display; retrieval uses the full standardized values. Weighted distances retain their own units.

The [SQLite bundle](docs/REPRESENTATION_BUNDLE.md) contains the complete handcrafted cache. Library queries, fingerprints, Atlas and analysis work without recordings. For comparisons with spectrograms, align the common 7,987 IDs and account for missing `fma_072059`. Handcrafted Atlas uses Euclidean distance; search uses calibrated weighted group distance.
