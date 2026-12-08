# Raw MERT similarity diagnostic

The user observed unusually high MERT similarities. The current reference vectors are the pinned MERT-v1-95M last-layer frame means, pooled over duration-weighted ten-second windows and L2-normalized. The [published MERT usage](https://huggingface.co/m-a-p/MERT-v1-95M) demonstrates time pooling and notes that useful layers vary by task. These features are not calibrated similarity probabilities.

`python scripts/fma.py diagnose` checks the existing 7,988-track FMA reference stores. It compares 128 independently sampled pair scores with SciPy cosine distance and checks retrieved scores independently. It also samples 20,000 distinct-track pairs with seed 42; no N-by-N matrix is built. Results are saved locally in `cache/fma_small/similarity_diagnostics.json`.

| Check | CLAP | MERT |
| --- | --- | --- |
| Pair cosine, 5th percentile | 0.120 | 0.673 |
| Pair cosine, median | 0.343 | 0.816 |
| Pair cosine, 95th percentile | 0.619 | 0.897 |
| Norm of the mean unit vector | 0.594 | 0.897 |
| Maximum error against independent SciPy calculation | 1.2e-7 | 3.6e-7 |

Both matrices are finite and unit-normalized to within 2e-7. Earlier full-corpus validation re-encoded the first, middle and last tracks through the query adapter and retrieved their own IDs at cosine 1.0 for both models. Cache IDs, dimensions, revisions and manifest fingerprints also passed validation.

No arithmetic or cache-identity error was found by these checks. The current MERT vectors have a substantial common direction: even different recordings tend to have high positive cosine. A result near 0.95 is therefore a raw cosine above this corpus's typical pair score, not a claim that the songs are 95% alike. Numeric scales differ across feature spaces. Correct arithmetic and self-retrieval do not establish semantic retrieval quality; listening comparisons are still needed.

The UI keeps raw rankings and embeddings and adds an **About these scores** panel. It reports a bounded, seeded sample of 4,096 library pairs for the selected representation. This sample is descriptive context, not a confidence score, significance test or quality evaluation. No centering, rescaling or layer change was silently applied.

Query-reference previews now make it possible to compare the active recording with retrieved songs directly. The same preview resolver serves MERT and CLAP library/upload queries, and is exposed in all three interfaces. Text-only CLAP queries have no source audio to preview.

Verification: **86 automated tests** passed, covering reference identity independent of result selection, bounded uploaded excerpts, native preview bytes, Gradio preview adaptation and unchanged cosine rankings. **23 Chromium checks** passed on the full corpus, with no page errors, including query playback for both models/input sources, query/grid exclusivity and persistence through filters and layout changes. [Query preview screenshot](images/query_reference.png).
