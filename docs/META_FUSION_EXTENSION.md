# Spectrogram fusion extension

This extends Vedant’s five-space study with two fixed teams, evaluated on the same 7,987 shared songs. Every song is a query, with self and same-artist recordings excluded. The endpoint is primary-genre precision@10. All members have equal weight.

Joined vectors average cosine scores from unit-normalized vectors. For handcrafted, this uses its standardized vector. Rank fusion sums reciprocal native ranks with offset 60, retaining calibrated group distance for handcrafted.

## Retrieval quality

| Method | Team | Precision@10 | 95% interval | Change vs handcrafted (pp) | Change vs STFT/PCA (pp) |
| --- | --- | ---: | --- | ---: | ---: |
| Joined vectors | STFT + Mel + CQT PCA | 0.2284 | 0.2233–0.2337 | -10.90 | +1.15 |
| Joined vectors | STFT + Mel + CQT PCA + Handcrafted | 0.3033 | 0.2976–0.3094 | -3.41 | +8.64 |
| Rank fusion | STFT + Mel + CQT PCA | 0.2187 | 0.2136–0.2238 | -11.88 | +0.17 |
| Rank fusion | STFT + Mel + CQT PCA + Handcrafted | 0.2443 | 0.2388–0.2495 | -9.31 | +2.74 |

Handcrafted alone scores 0.3374. Individual STFT, Mel and CQT PCA score 0.2169, 0.2139 and 0.2147 respectively. STFT/PCA is the strongest individual spectrogram in this evaluation.

Joined fusion of the three spectrograms improves on STFT/PCA by 1.15 percentage points. Adding handcrafted to those three raises joined-fusion precision to 0.3033, above every individual spectrogram and below handcrafted alone by 3.41 points. Rank fusion of the four reaches 0.2443 and remains below handcrafted by 9.31 points.

Intervals bootstrap query songs 1,000 times with a fixed gallery. Paired gain tests use 2,000 resamples. The 18 tests compare both target teams and methods against the four individual baselines, plus the two incremental comparisons against the better of the three-spectrogram recommender and handcrafted. Holm adjustment is applied across all 18 tests. These fixed teams were specified before this extension was evaluated.

![Fixed-team comparison](images/meta_q3_spectrogram_fusion.png)

## Extended disagreement analysis

The saved analysis retains all ten individual-space pair points and adds both requested teams. For a three- or four-member team, disagreement is one minus the mean of all pairwise top-ten Jaccard overlaps among its members. Gain is team precision minus the precision of the best individual member. This measures internal diversity and performance for teams of different sizes.

A separate incremental comparison treats the three-spectrogram fused recommender as one component and handcrafted as the other. Its disagreement is one minus the top-ten Jaccard overlap between these two recommenders. Gain compares the four-space result with the better component. Equal weight per original space gives the spectrogram family three shares and handcrafted one share; this differs from giving the two component recommenders equal weight.

| Method | Three-space recommender vs handcrafted disagreement | Four-space gain vs better component (pp) | 95% paired interval (pp) |
| --- | ---: | ---: | --- |
| concat | 0.9932 | -3.41 | -4.04 to -2.80 |
| rrf | 0.9939 | -9.31 | -10.01 to -8.65 |

Both component comparisons have almost disjoint recommendations, yet their equal-per-space combinations lose precision relative to handcrafted. The 13 team/component gain tests in each method receive their own Holm correction. The new team points are descriptive extensions; no new correlation pooling teams of different sizes is claimed.

![Extended disagreement](images/meta_q3_disagreement_extended.png)

## Reproduce and inspect

```bash
.venv/bin/python scripts/extend_meta_fusion.py
```

The script reuses validated feature stores and `scripts/meta_analysis.py` scoring. It evaluates precision without computing full-ranking average precision. It caches per-query precision and top-ten lists under `cache/fma_small/meta_analysis/extension_*/` and resumes from a completed archive. The compact, ID-aligned report is committed as `music_genome/analysis/meta/fusion_results.json`.

The UI shows the original fusion comparison and the new fixed-team comparison. The extended disagreement plot and the original Shapley, cost and genre-specific analyses are available in these reports.
