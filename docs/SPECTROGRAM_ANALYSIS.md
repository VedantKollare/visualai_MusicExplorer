# Person 3 meta-analysis: what the six spectrogram spaces retrieve

This analysis covers the full FMA Small corpus: **7,987 tracks** (7,988 usable in the manifest; `fma_072059` failed extraction as near-silent, and it is logged in `failures.jsonl`). It compares six spaces: three transforms (STFT, Mel, CQT) × two descriptors (HOG, LBP). Similarity is cosine; every query is ranked against the whole corpus.

Reproduce with `python scripts/fma.py spectro-analysis --robustness 200 --workers 10`. Raw numbers are in `cache/fma_small/spectrogram/analysis/` (`results.json`, `per_query.npz`, `robustness.json`). It runs in about 5 minutes on 10 CPU cores.

**Relevance** means the retrieved track shares the query's top-level FMA genre. There are 8 genres with about 1,000 tracks each, so a random ranking scores 0.123. Genre is a coarse, imperfect proxy for musical similarity. These results measure **image similarity that happens to agree with genre labels**, not perceived similarity.

**Uncertainty:** 95% intervals are bootstrap intervals over the 7,987 queries. Two spaces "differ" only when the paired bootstrap interval of their per-query difference excludes zero.

## 1. Every space beats chance, by about 2x at the top of the list

![Retrieval quality](images/spectro_analysis_retrieval.png)

| Space | P@10 (artist excluded) | mAP (artist excluded) | P@10 (artist allowed) |
| --- | --- | --- | --- |
| Mel + LBP | **0.288** [0.283, 0.294] | 0.183 | 0.310 |
| CQT + LBP | 0.281 [0.276, 0.287] | **0.189** [0.187, 0.191] | 0.304 |
| CQT + HOG | 0.261 [0.256, 0.266] | 0.185 | 0.277 |
| Mel + HOG | 0.260 [0.255, 0.265] | 0.184 | 0.275 |
| STFT + LBP | 0.239 [0.235, 0.244] | 0.166 | 0.259 |
| STFT + HOG | 0.232 [0.227, 0.237] | 0.170 | 0.247 |
| Chance | 0.123 | 0.123 | 0.123 |

- **The transform matters.** Mel and CQT beat linear STFT in every comparison, and every one of those differences excludes zero. Most musical energy sits in the low frequencies, which a linear axis squeezes into a few rows of a 128-row image. That reading is plausible, but this analysis does not test it directly.
- **The descriptor matters most at the top of the list.** LBP beats HOG on P@10 for Mel and for CQT, by +0.028 and +0.021. On mAP, which looks at the whole ranking, the gap closes: Mel HOG vs LBP is not separated. So LBP finds better *nearest* neighbours, while overall genre ordering is similar.
- **Mel + HOG and CQT + HOG are statistically indistinguishable** (P@10 difference -0.001 [-0.006, 0.004]).
- **The artist effect is small.** 85% of tracks share an artist with another track, and one artist has 208. Yet excluding the query's own artist costs only 0.015 to 0.022 P@10. Same-artist production style is not what drives these results.
- **The absolute level is modest.** About 7 of every 10 top-10 neighbours come from a different genre. mAP is only 0.05 to 0.07 above chance, so genre information is concentrated in the closest few neighbours.

## 2. Genres are retrieved locally, not clustered globally

Silhouette scores by genre (cosine) are **negative in every space**, from -0.09 (CQT + HOG) to -0.21 (STFT + LBP). On average, a track is closer to tracks of other genres than to its own. Genre shows up in the immediate neighbourhood (above), but the spaces do not separate into genre clusters. Clustering or a 2D map coloured by genre would therefore mislead in this prong.

![Precision by genre](images/spectro_analysis_genres.png)

- **Hip-Hop is by far the easiest** (P@10 0.39 to 0.52 in every space). That fits a consistent visual signature: a strong beat grid of vertical onsets plus heavy low-frequency energy.
- **Pop and Electronic are hardest** (0.13 to 0.21), with Experimental close behind. These are the most internally varied genres.
- **Descriptors favour different genres.** Folk and Rock do better with LBP (Folk 0.39 with CQT + LBP, against 0.31 with CQT + HOG). Electronic does better with HOG in every transform. That is consistent with HOG's oriented edges (onsets, held notes) suiting beat-driven music, and LBP's texture suiting acoustic timbre. That interpretation is a hypothesis, not a tested result.

## 3. The six spaces disagree about *which* tracks are similar

![Neighbour overlap](images/spectro_analysis_overlap.png)
![Agreement of similarities](images/spectro_analysis_agreement.png)

- **Top-10 neighbour overlap is low.** Jaccard@10 between spaces ranges from 0.006 to 0.094. That is 10 to 150 times the random level (0.0006), so the spaces are related. But two spaces with near-equal genre precision (Mel + HOG and CQT + HOG, overlap 0.032) still return mostly different songs. Equal accuracy does not mean equal notions of similarity.
- **The descriptor shapes the similarity structure more than the transform.** Spearman correlations over 200,000 random track pairs are highest within a descriptor: STFT + LBP vs Mel + LBP is 0.87, and STFT + HOG vs Mel + HOG is 0.78. Within a transform, across descriptors, they are lower (0.47 to 0.64). Switching HOG to LBP changes the geometry more than switching STFT to Mel.

## 4. HOG spaces have strong hubs

| Space | k-occurrence skewness | Most frequent neighbour | Never in anyone's top 10 | Share held by top 1% |
| --- | --- | --- | --- | --- |
| CQT + HOG | 5.3 | 363 lists | 26.6% | 14.2% |
| Mel + HOG | 5.0 | 404 lists | 24.8% | 13.2% |
| STFT + HOG | 4.0 | 222 lists | 20.8% | 11.7% |
| Mel + LBP | 2.8 | 139 lists | 9.0% | 7.3% |
| STFT + LBP | 2.5 | 109 lists | 7.4% | 6.4% |
| CQT + LBP | 2.4 | 151 lists | 9.8% | 6.5% |

Hubness is a known effect of high-dimensional spaces. In the 3,780-dimensional HOG spaces, one track appears in up to 404 other tracks' top 10, while a quarter of the corpus is never recommended at all. In the app, HOG queries will keep surfacing the same few "hub" tracks; the 160-dimensional LBP spaces spread recommendations much more evenly. A hubness reduction (for example, centring or a mutual-proximity correction) is a sensible follow-up. It must be applied identically to the corpus and to queries.

**Score scales differ by space.** The median cosine between different tracks is 0.86 to 0.88 for HOG and 0.95 to 0.97 for LBP (CQT + LBP's 5th percentile is already 0.90). Raw cosines cannot be compared across spaces, as the app already warns.

## 5. Robustness: which changes does each space survive?

There were 200 queries, 25 per genre, seeded. Each track was modified and searched against the full corpus. The table shows how often the original came back in the top 10 (Recall@10).

![Robustness](images/spectro_analysis_robustness.png)

This tests near-duplicate recognition (finding *the same recording*), not genre.

- **Gain is invariant everywhere (1.00), by design.** Peak-relative dB discards absolute loudness.
- **CQT + HOG is the most robust space by far.** It scores at least 0.94 on every change, including 10 dB SNR noise (0.95) and the 2 kHz low-pass (1.00).
- **The low-pass result follows from the frequency axes.** CQT's 84 bins stop near 4.2 kHz, so cutting above 2 kHz blanks only its top dozen rows. On linear STFT the same cut blanks over 80% of the image, and STFT falls to 0.00 to 0.01. Mel sits between them (HOG 0.50).
- **LBP is fragile.** It collapses under heavier noise (0.01 to 0.58), under the low-pass (0.00 to 0.03), and under tempo x1.1 (0.07 to 0.10). The tempo collapse is asymmetric: tempo x0.9 stays at 0.90 to 0.99. A faster version is about 2.7 s shorter, so it is zero-padded at the end of the fixed 30 s timeline. That changes the last of LBP's four time tiles. This is mainly an artefact of the fixed timeline plus spatial tiling, and it should be reported that way, not as LBP failing on tempo in general.
- **Pitch shifts mostly survive** in Mel and CQT (at least 0.99, except Mel + LBP at -2 semitones, 0.16). STFT + LBP fails at -2 semitones (0.04). We have not identified why downward shifts hurt LBP more than upward ones.

## What this means for the project

1. **For genre-like retrieval in the app, default to Mel + LBP or CQT + LBP.** They have the best top-10 genre precision, and their recommendations are spread more evenly. Use CQT + HOG when robustness to degraded audio matters.
2. **The transform and descriptor choices genuinely change what "similar" means.** Low neighbour overlap, combined with similar accuracy, is the strongest finding for the "representations define similarity" theme. It also motivates the Compare view.
3. **Caveats for the report:**
   - Genre is the only label FMA Small provides.
   - Spectrogram images are position-dependent, so the same pattern at a different time scores lower.
   - The LBP tempo result reflects padding to the fixed timeline.
   - None of this measures perceived similarity; that needs a listening test.

## Corpus facts used above

- 8 genres: 994 to 1,000 tracks each after exclusions.
- 2,303 artists. The median artist has 1 track; the maximum is 208. 85% of tracks share an artist with at least one other track.
- Extraction (Windows 11, 10 CPU workers): 12.8 minutes for 7,988 tracks; 0.67 s per track per worker; 884 MB peak RSS; 1.8 GB cache including 663 MB of checkpoints.
