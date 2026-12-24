"""Display Vedant's agreement study and the shared fusion comparisons."""
from music_genome.ui.takeaway import takeaway
import json
from pathlib import Path
import streamlit as st

from music_genome.settings import ROOT
from music_genome.ui.help import question_section
from music_genome.ui.chart_panel import chart_panel
from .charts import agreement_cells, attribute_cells, heatmap, fusion_comparison, original_fusion_comparison

RESULTS = Path(__file__).with_name('agreement_results.json')



def _ranking_panel(study, spaces, defaults, key, count, candidates):
    selected = st.multiselect('Methods to compare', spaces, default=defaults,
        format_func=lambda name: study['labels'][name], key=key)
    names = [study['labels'][name] for name in selected]
    cells = agreement_cells(study, 'spearman')
    shown = cells[cells.Row.isin(names) & cells.Column.isin(names)]
    if len(selected) < 2:
        st.info('Choose at least two methods to compare their rankings.')
        return
    with chart_panel('Full-catalogue ranking agreement',
            f'{count} genre-stratified queries · {candidates:,} candidates per query',
            'Compare full rankings for the same query songs. Hover for mean Spearman and query-bootstrap intervals.',
            metrics=('Spearman correlation', '95% interval')):
        st.altair_chart(heatmap(shown, 'Ranking agreement', names, names, signed=True), width='stretch')
    strongest = shown[shown.Row.ne(shown.Column)].sort_values('Value', ascending=False).iloc[0]
    takeaway(f'{strongest.Row} and {strongest.Column} have the strongest agreement among the selected methods (ρ = {strongest.Value:.3f}). Similar full rankings need not yield the same first ten songs or the same genre accuracy.')


def render_ranking_agreement(correlation, path):
    count, candidates = correlation['queries'], correlation['candidates_per_query']
    with question_section('How similarly do all methods rank the catalogue?',
            results=f'Spearman correlation · {count} query songs',
            help=f'{count} query songs are sampled across eight genres with seed {correlation["seed"]}. All methods rank the same {candidates:,} candidates per query, excluding self and retaining same-artist songs. Raw cosine is used before CSLS; Handcrafted uses negative calibrated group distance. Spearman uses average ranks for ties. Cells average per-query correlations; 95% intervals bootstrap query songs with the gallery fixed. Handcrafted ablations remove one group at a time, renormalizing equal weights over the retained five groups with preprocessing and calibration frozen. This measures ranking agreement, not genre accuracy.'):
        st.caption(f'Saved study · {correlation["tracks"]:,} shared recordings · {count} query songs · self excluded')
        across, spectrogram, handcrafted = st.tabs(['All methods', 'Spectrogram methods', 'Handcrafted ablations'])
        with across:
            st.caption('Compare representation families. Six representatives are selected initially; all 15 methods are available.')
            defaults = ['CLAP', 'MERT', 'Handcrafted', 'stft_pca', 'mel_pca', 'cqt_pca']
            _ranking_panel(correlation, correlation['spaces'], defaults,
                'song_correlation_methods', count, candidates)
        with spectrogram:
            st.caption('Agreement within the twelve STFT/Mel/CQT × HOG/LBP/pixels/PCA spaces, before CSLS.')
            spaces = [name for name in correlation['spaces'] if name.startswith(('stft_', 'mel_', 'cqt_'))]
            _ranking_panel(correlation, spaces, spaces, 'spectrogram_correlation_methods', count, candidates)
        with handcrafted:
            st.caption('All six groups versus six leave-one-group-out variants. Remaining group weights are equal and renormalized; no preprocessing is refitted.')
            study = correlation.get('handcrafted_ablations')
            if study:
                _ranking_panel(study, study['spaces'], study['spaces'],
                    'handcrafted_correlation_methods', count, candidates)
                cells = agreement_cells(study, 'spearman')
                baseline = cells[(cells.Row == study['labels']['Handcrafted']) & cells.Column.ne(cells.Row)]
                changed = baseline.sort_values('Value').iloc[0]
                takeaway(f'{changed.Column} changes the full-baseline ranking most (mean ρ = {changed.Value:.3f}). This measures ranking sensitivity, not the group’s effect on genre precision.')
            else:
                st.info('Prepare the handcrafted ablation study with scripts/prepare_song_correlation.py.')
        st.download_button('Download 100-query correlations', path.read_text(),
            'song_correlation_results.json', mime='application/json', key='song_correlation_download')


def render():
    """Use numeric heatmaps and saved fusion plots without loading any audio models."""
    report = json.loads(RESULTS.read_text())
    names = [report['labels'][space] for space in report['spaces']]
    correlation_path = RESULTS.with_name('song_correlation_results.json')
    if correlation_path.is_file():
        render_ranking_agreement(json.loads(correlation_path.read_text()), correlation_path)
    with question_section('Does combining representations improve genre retrieval?', results='Fusion comparison results',
                 help='Purpose: test whether complementary information from several spaces improves same-genre retrieval beyond a single representation. Genre precision@10 excludes self and same-artist recordings. Joined vectors average cosine scores of unit vectors, including the standardized handcrafted vector. Rank fusion sums 1/(60 + native rank). Whiskers show query-bootstrap 95% intervals. The original plot includes artist-held-out team selection; the extra fixed three- and four-space teams use every shared query song.'):
        st.caption('Five aligned spaces: STFT, Mel and CQT PCA, CLAP and Handcrafted. MERT is outside this study; genre labels are the evaluation proxy.')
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
        takeaway(f"The best single space reaches {best_single['Mean']:.1%} precision; the strongest displayed full-catalogue fusion reaches {best_fused['Mean']:.1%}. These combinations {'improve on' if best_fused['Mean']>best_single['Mean'] else 'do not exceed'} the strongest single-space point estimate. Held-out rows use a separate query subset.")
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
                takeaway(f"Joined spectrogram vectors reach {joined[0]['p_at_10']['mean']:.1%} precision; adding handcrafted reaches {joined[1]['p_at_10']['mean']:.1%}, versus {extra_report['singles']['Handcrafted']['mean']:.1%} for handcrafted alone. The added spaces change retrieval without necessarily improving it.")
    with question_section('Do the representations recommend the same songs?', results='Ranking and neighbour agreement results',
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
        takeaway(f"{pair.Row} and {pair.Column} have the strongest ranking agreement ({pair.Value:.2f}). Agreement measures redundancy of rankings, not their genre accuracy.")
    with question_section('Which musical differences does each space respond to?', results='Musical attribute correspondence results',
                 help='Purpose: interpret what acoustic differences drive each space’s ranking. Spearman correlation compares each representation’s similarity scores with closeness in measured musical attributes, averaged over the same 50 queries. Positive values mean similarly ranked songs have similar attributes. Group closeness uses calibrated handcrafted distances; named attributes use absolute differences in standardized measurements. The Handcrafted row partly reflects its own construction.'):
        with chart_panel('Musical attribute correspondence', 'Same 50 queries · similarity versus measured attribute closeness',
                'Identify which acoustic differences align with each representation’s ranking. The handcrafted row partly reflects its own construction.', metrics=('Spearman correlation', '95% interval')):
            st.altair_chart(heatmap(attribute_cells(report), 'Musical attributes', names,
                                   report['agreement']['aspects'], signed=True), width='stretch')
        takeaway('Attribute correlations describe which measured differences align with retrieval. They are associations; the handcrafted row partly reflects the features used to build that space.')
    st.download_button('Download full meta-analysis report', (ROOT / 'docs/META_ANALYSIS.md').read_text(),
                       'META_ANALYSIS.md', mime='text/markdown', key='meta_report')
