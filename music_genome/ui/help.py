"""Header tooltips and consistent definitions for displayed graph metrics."""
from contextlib import contextmanager
import streamlit as st

METRICS = {
    'Recording count': 'Number of catalog rows in each group. Source counts include every inventoried recording; usable counts include only rows retained by preparation checks.',
    'Artist concentration': 'Artist names are sorted from most to fewest recordings. The curve is the cumulative fraction of recordings with known artist names accounted for by the first n names.',
    'Excerpt duration': 'Actual duration in seconds of the prepared excerpt before extractor-specific windowing or padding. Histogram bars count recordings in each duration bin.',
    'Metadata coverage': 'Fraction of usable recordings with a nonempty supplied field. Empty fields and unknown annotations remain missing; this measure does not impute or predict metadata.',
    'Cosine similarity': 'Dot product after L2 normalization. Values range from −1 to 1. Higher means closer vector directions; score baselines depend on the representation.',
    'Route position': 'Ordered step along the bridge. Intermediate targets normalize convex mixtures of adjacent waypoint vectors. Both guided and random songs are compared with those same targets.',
    'Original song recovery': 'Fraction of edited queries whose nearest clean recording is their original song, among 250 candidates including the original. Chance is 1/250.',
    'Neighbour retention': 'Intersection of clean and edited top-ten neighbour sets, divided by ten. The original recording is excluded from both sets. One means all ten neighbours were retained.',
    'Genre precision@10': 'Fraction of the ten retrieved songs sharing the query’s primary genre, averaged across queries. Self is excluded. Fusion additionally excludes songs by the same artist.',
    'Precision change': 'Edited precision minus clean precision for paired queries. Percentage-point plots multiply this difference by 100. Negative values indicate lower precision after editing.',
    'Ablation change': 'Genre precision with one descriptor group removed minus precision using every group. Remaining weights are renormalized. A negative change means the removed group helped retrieval.',
    '95% interval': 'Percentile interval from resampling query songs with replacement while keeping the reference gallery fixed. For a change, the same sampled query indices are used in both conditions.',
    'Relative vector drift': 'Edited-to-original distance divided by the median clean distance from that song to other songs. Zero indicates no movement; one is a typical between-song distance. Uses each space’s declared distance.',
    'Genre precision@k': 'Mean fraction of the k nearest other songs sharing the query’s primary genre. The same seeded sample and k are used for each descriptor-group comparison.',
    'Adjusted Rand index': 'ARI (adjusted Rand index) asks: do pairs of songs that share a genre also share a cluster? It compares same/different-cluster decisions with same/different-genre decisions over song pairs, then subtracts expected chance agreement. One is identical grouping, about zero is chance-level agreement, and negatives are possible. Cluster IDs need not match genre names.',
    'Adjusted mutual information': 'AMI (adjusted mutual information) asks: how much does knowing a song’s cluster tell us about its genre? It measures information shared by cluster and genre labels, subtracts expected agreement from random assignments with the same group sizes, and normalizes using their mean entropy. One is perfect agreement, about zero is chance-level agreement, and negatives are possible. It is not classification accuracy; cluster IDs need not match genre names.',
    'Joined vectors': 'Early fusion: L2-normalize each representation vector, concatenate the vectors, then compare the joined vectors by cosine. With m equally weighted spaces this equals (cosine₁ + … + cosineₘ)/m, so each space contributes equally regardless of its dimensionality. Handcrafted uses its imputed, standardized vector before L2 normalization here; its standalone and rank-fusion retrieval instead use calibrated group distances.',
    'Rank fusion': 'Late fusion (reciprocal rank fusion): rank candidates separately in each space, then score each candidate by Σ 1/(60 + rank), where rank 1 is best. Sort the summed scores in descending order. A candidate supported by several lists rises; raw cosine/distance magnitudes are not combined. Foundation and spectrogram lists use cosine; handcrafted uses its calibrated group distance. Self and same-artist candidates are excluded.',
    'Fusion evaluation': 'All five = STFT PCA, Mel PCA, CQT PCA, CLAP and Handcrafted; MERT is not in this study. Each query searches the 7,987-song shared gallery after excluding itself and recordings with the same supplied artist name. The all-five and fixed spectrogram-team rows use every query. For selected-team rows, choose the team on one random half of artist names (seed 42), then evaluate queries from the other half against the same gallery. Those rows use fewer queries and are not directly paired with full-catalog rows. Whiskers resample queries, not artists; compare point estimates with their uncertainty.',
    'Genre silhouette': 'For each song, (b−a)/max(a,b), where a is mean distance within its genre and b is the smallest mean distance to another genre. Larger values indicate more separated genre groups.',
    'Balanced accuracy': 'Recall is computed separately for each true genre and averaged with equal genre weights. This prevents common genres from dominating the score.',
    'Macro F1': 'Compute F1 = 2 × precision × recall / (precision + recall) for each genre, then average equally across genres.',
    'Confusion fraction': 'Each row contains recordings of one true genre. A cell is the fraction assigned to its predicted genre column. A strong diagonal indicates correct predictions.',
    'Mean audio–text cosine': 'Average CLAP cosine between recordings of the source genre and a candidate genre text vector. Text vectors are normalized means of the fixed prompt-template embeddings.',
    'Spearman correlation': 'Correlation of the two rank lists, with tied values assigned average ranks. One means identical order, zero no monotonic association, and −1 reverse order. Heatmaps average per-query correlations.',
    'Jaccard@10': 'Number of songs shared by two top-ten lists divided by the number in their union. Five shared songs gives 5/15 = 0.333. One is identical lists and zero is disjoint lists.',
    'Raw attribute': 'The selected descriptor is plotted in its original measured units, before imputation or standardization. Dots are songs; boxes show quartiles and median, with whiskers spanning the observed range.',
    'Random baseline': 'Expected same-genre fraction when eligible neighbours are sampled uniformly. The reported baseline accounts for the study’s genre frequencies and exclusion rules.',
}


@contextmanager
def section(label, *, help, expanded=False, explain=False, **kwargs):
    """Keep drawer headers plain; optionally explain the study inside the drawer."""
    with st.expander(label, expanded=expanded, **kwargs):
        if explain or st.session_state.get('main_tab') == 'Analysis':
            with st.popover('Method and scope', icon=':material/info:'):
                st.write(help)
        yield


def metric_help(*names):
    """Place a question-mark definition next to each metric above a graph."""
    with st.container(horizontal=True, gap='medium'):
        for name in names:
            st.caption(name, help=METRICS[name])


@contextmanager
def question_section(question, *, help, results='Results', expanded=True):
    """Keep the question visible while results, methods and takeaway collapse together."""
    st.subheader(question, help=help)
    with section(results, help=help, expanded=expanded, explain=True):
        yield
