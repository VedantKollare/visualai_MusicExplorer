"""Display Vedant's agreement study and the shared fusion comparisons."""
import json
from pathlib import Path
import streamlit as st

from music_genome.settings import ROOT
from music_genome.ui.help import section, metric_help
from .charts import agreement_cells, attribute_cells, heatmap, fusion_comparison, original_fusion_comparison

RESULTS = Path(__file__).with_name('agreement_results.json')


def render():
    """Use numeric heatmaps and saved fusion plots without loading any audio models."""
    st.subheader('Meta-analysis across representations', help='Purpose: test whether spaces encode complementary information. Fusion asks whether combining spaces improves same-genre retrieval. Agreement measures how similar their rankings are, while attribute correlations help interpret their differences. This study uses five aligned spaces, excluding MERT; genre is an evaluation proxy for musical similarity.')
    report = json.loads(RESULTS.read_text())
    names = [report['labels'][space] for space in report['spaces']]
    with section('Does combining representations improve genre retrieval?', expanded=True, explain=True,
                 help='Purpose: test whether complementary information from several spaces improves same-genre retrieval beyond a single representation. Genre precision@10 excludes self and same-artist recordings. Joined vectors average cosine scores of unit vectors, including the standardized handcrafted vector. Rank fusion sums 1/(60 + native rank). Whiskers show query-bootstrap 95% intervals. The original plot includes artist-held-out team selection; the extra fixed three- and four-space teams use every shared query song.'):
        metric_help('Joined vectors', 'Rank fusion', 'Fusion evaluation')
        metric_help('Genre precision@10', '95% interval', 'Random baseline')
        original = json.loads(RESULTS.with_name('original_fusion_results.json').read_text())
        st.altair_chart(original_fusion_comparison(original), width='stretch')
        extra = RESULTS.with_name('fusion_results.json')
        if extra.is_file():
            st.altair_chart(fusion_comparison(json.loads(extra.read_text())), width='stretch')
            st.caption('Three spectrograms = STFT, Mel and CQT PCA. The dashed line is the random baseline.')
    with section('Do the representations recommend the same songs?', expanded=True, explain=True,
                 help='Purpose: identify redundant or complementary retrieval behaviour. For each of 50 genre-stratified queries, compare pairs of representations after self exclusion. Spearman correlates full candidate rankings. Jaccard@10 divides the top-ten intersection by its union. Cells average across queries; hover intervals bootstrap those same queries. Diagonal cells equal one by identity.'):
        first, second = st.columns(2)
        with first:
            metric_help('Spearman correlation')
            st.altair_chart(heatmap(agreement_cells(report, 'spearman'), 'Ranking agreement', names, names, signed=True), width='stretch')
        with second:
            metric_help('Jaccard@10')
            st.altair_chart(heatmap(agreement_cells(report, 'jaccard_at_10'), 'Neighbour agreement', names, names), width='stretch')
    with section('Which musical differences does each space respond to?', expanded=True, explain=True,
                 help='Purpose: interpret what acoustic differences drive each space’s ranking. Spearman correlation compares each representation’s similarity scores with closeness in measured musical attributes, averaged over the same 50 queries. Positive values mean similarly ranked songs have similar attributes. Group closeness uses calibrated handcrafted distances; named attributes use absolute differences in standardized measurements. The Handcrafted row partly reflects its own construction.'):
        metric_help('Spearman correlation')
        st.altair_chart(heatmap(attribute_cells(report), 'Musical attributes', names,
                               report['agreement']['aspects'], signed=True), width='stretch')
    st.download_button('Download full meta-analysis report', (ROOT / 'docs/META_ANALYSIS.md').read_text(),
                       'META_ANALYSIS.md', mime='text/markdown', key='meta_report')
