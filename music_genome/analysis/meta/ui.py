"""Display Vedant's agreement study and the shared fusion comparisons."""
import json
from pathlib import Path
import streamlit as st

from music_genome.settings import ROOT
from music_genome.ui.help import section
from music_genome.ui.chart_panel import chart_panel
from .charts import agreement_cells, attribute_cells, heatmap, fusion_comparison, original_fusion_comparison

RESULTS = Path(__file__).with_name('agreement_results.json')


def render():
    """Use numeric heatmaps and saved fusion plots without loading any audio models."""
    st.subheader('Meta-analysis across representations', help='Purpose: test whether spaces encode complementary information. Fusion asks whether combining spaces improves same-genre retrieval. Agreement measures how similar their rankings are, while attribute correlations help interpret their differences. This study uses five aligned spaces, excluding MERT; genre is an evaluation proxy for musical similarity.')
    report = json.loads(RESULTS.read_text())
    names = [report['labels'][space] for space in report['spaces']]
    with section('Does combining representations improve genre retrieval?', expanded=True,
                 help='Purpose: test whether complementary information from several spaces improves same-genre retrieval beyond a single representation. Genre precision@10 excludes self and same-artist recordings. Joined vectors average cosine scores of unit vectors, including the standardized handcrafted vector. Rank fusion sums 1/(60 + native rank). Whiskers show query-bootstrap 95% intervals. The original plot includes artist-held-out team selection; the extra fixed three- and four-space teams use every shared query song.'):
        original = json.loads(RESULTS.with_name('original_fusion_results.json').read_text())
        with chart_panel('Single spaces versus fusion',
                'Genre precision@10 · points are means, whiskers are 95% intervals; dashed line is random retrieval.',
                'Does combining feature spaces recover more same-genre neighbours than a single representation? Full-catalogue and held-out-query rows use different evaluation samples; see Methods for scope.',
                metrics=('Genre precision@10', '95% interval', 'Random baseline'),
                methods=('Joined vectors', 'Rank fusion', 'Fusion evaluation')):
            st.altair_chart(original_fusion_comparison(original), width='stretch')
        singles = [r for r in original['rows'] if r['Method']=='Single representation']
        full = [r for r in original['rows'] if r['Evaluation']=='Full shared catalog' and r['Method']!='Single representation']
        best_single, best_fused = max(singles,key=lambda r:r['Mean']), max(full,key=lambda r:r['Mean'])
        st.caption(f"The best single space reaches {best_single['Mean']:.1%} precision; the strongest displayed full-catalogue fusion reaches {best_fused['Mean']:.1%}. These combinations {'improve on' if best_fused['Mean']>best_single['Mean'] else 'do not exceed'} the strongest single-space point estimate. Held-out rows use a separate query subset.")
        extra = RESULTS.with_name('fusion_results.json')
        if extra.is_file():
            with chart_panel('Spectrogram fusion versus its components',
                    'STFT, Mel and CQT PCA · fixed teams evaluated on every shared query song.',
                    'Test whether three spectrogram spaces complement one another and whether adding handcrafted features improves their genre retrieval.',
                    metrics=('Genre precision@10', '95% interval', 'Random baseline'),
                    methods=('Joined vectors', 'Rank fusion', 'Fusion evaluation')):
                extra_report = json.loads(extra.read_text())
                st.altair_chart(fusion_comparison(extra_report), width='stretch')
                joined = [r for r in extra_report['fusion'] if r['method']=='concat']
                st.caption(f"Joined spectrogram vectors reach {joined[0]['p_at_10']['mean']:.1%} precision; adding handcrafted reaches {joined[1]['p_at_10']['mean']:.1%}, versus {extra_report['singles']['Handcrafted']['mean']:.1%} for handcrafted alone. The added spaces change retrieval without necessarily improving it.")
    with section('Do the representations recommend the same songs?', expanded=True, explain=True,
                 help='Purpose: identify redundant or complementary retrieval behaviour. For each of 50 genre-stratified queries, compare pairs of representations after self exclusion. Spearman correlates full candidate rankings. Jaccard@10 divides the top-ten intersection by its union. Cells average across queries; hover intervals bootstrap those same queries. Diagonal cells equal one by identity.'):
        first, second = st.columns(2)
        with first, chart_panel('Ranking agreement', '50 genre-stratified queries · full candidate rankings',
                'Spearman correlation tests whether two representations rank the same candidate songs similarly. Values average per-query correlations.', metrics=('Spearman correlation', '95% interval')):
            st.altair_chart(heatmap(agreement_cells(report, 'spearman'), 'Ranking agreement', names, names, signed=True), width='stretch')
        with second, chart_panel('Neighbour agreement', 'Same queries · top-ten candidate sets',
                'Jaccard overlap tests whether users receive the same songs even when the full rankings differ.', metrics=('Jaccard@10', '95% interval')):
            st.altair_chart(heatmap(agreement_cells(report, 'jaccard_at_10'), 'Neighbour agreement', names, names), width='stretch')
    cells = agreement_cells(report, 'spearman')
    pair = cells[cells.Row.ne(cells.Column)].sort_values('Value', ascending=False).iloc[0]
    st.caption(f"{pair.Row} and {pair.Column} have the strongest ranking agreement ({pair.Value:.2f}). Agreement measures redundancy of rankings, not their genre accuracy.")
    with section('Which musical differences does each space respond to?', expanded=True, explain=True,
                 help='Purpose: interpret what acoustic differences drive each space’s ranking. Spearman correlation compares each representation’s similarity scores with closeness in measured musical attributes, averaged over the same 50 queries. Positive values mean similarly ranked songs have similar attributes. Group closeness uses calibrated handcrafted distances; named attributes use absolute differences in standardized measurements. The Handcrafted row partly reflects its own construction.'):
        with chart_panel('Musical attribute correspondence', 'Same 50 queries · similarity versus measured attribute closeness',
                'Identify which acoustic differences align with each representation’s ranking. The handcrafted row partly reflects its own construction.', metrics=('Spearman correlation', '95% interval')):
            st.altair_chart(heatmap(attribute_cells(report), 'Musical attributes', names,
                                   report['agreement']['aspects'], signed=True), width='stretch')
    st.caption('Attribute correlations describe which measured differences align with retrieval. They are associations; the handcrafted row partly reflects the features used to build that space.')
    st.download_button('Download full meta-analysis report', (ROOT / 'docs/META_ANALYSIS.md').read_text(),
                       'META_ANALYSIS.md', mime='text/markdown', key='meta_report')
