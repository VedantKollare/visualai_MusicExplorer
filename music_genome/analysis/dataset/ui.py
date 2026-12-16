"""Explore catalogue composition, annotation structure and cached acoustic measurements."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from music_genome.settings import DATA
from music_genome.ui.help import section, metric_help
from . import acoustics, charts, metrics


def render(explorer):
    """Keep source metadata separate from audio-derived estimates."""
    frame = metrics.recordings(explorer.tracks)
    source = metrics.inventory(DATA / 'inventory.csv')
    st.subheader('Dataset EDA', help='Purpose: identify sampling biases and acoustic variation before interpreting retrieval or genre scores. Metadata summaries use the usable catalogue. Acoustic summaries reuse raw handcrafted descriptors, aligned by track ID, without loading or decoding audio.')
    artists = metrics.entity_counts(frame, 'Artist')
    albums = metrics.entity_counts(frame, 'Album')
    a, b, c = st.columns(3)
    a.metric('Usable recordings', f'{len(frame):,}', help='Prepared catalogue rows after licence, decoding and silence checks.')
    b.metric('Artist names', f'{len(artists):,}', help='Unique nonempty supplied artist names; these are names, not verified performer identities.')
    c.metric('Artist–album groups', f'{len(albums):,}', help='Unique (artist name, album title) pairs with both fields present. Pairing prevents unrelated albums with identical titles from being merged, but can split compilations.')
    composition(frame, source)
    creators(frame, artists, albums)
    annotations(explorer.tracks, frame)
    acoustic_analysis(explorer, frame)
    quality(frame, source)
    st.download_button('Download catalog metadata (CSV)', frame.to_csv(index=False), 'dataset_metadata.csv', mime='text/csv')


def composition(frame, source):
    summary = metrics.genre_summary(frame, source)
    with section('Does song balance hide artist imbalance?', expanded=True, explain=True,
                 help='Compare the number of distinct supplied artist names and the largest artist’s share within each primary genre. Equal song counts need not provide equal creator diversity. The table retains exact song totals and source exclusions; comparisons use the usable catalogue.'):
        st.write(f"Song counts are nearly balanced: **{summary.Songs.min():,}–{summary.Songs.max():,} per genre**. "
                 'Artist coverage and dominance reveal a different balance.')
        left, right = st.columns(2)
        with left:
            st.markdown('**How many artist names represent each genre?**', help='Distinct nonempty artist names among recordings with this primary genre. An artist appearing in several genres is counted once in each of those genres.')
            st.altair_chart(charts.bars(summary, 'Genre', 'Artist names', 'Distinct artist names'), width='stretch')
        with right:
            st.markdown('**How much does the largest artist contribute?**', help='Number of recordings credited to the most frequent artist name in a genre, divided by all usable recordings in that genre. A large share means a single creator can influence genre-level statistics.')
            st.altair_chart(charts.bars(summary, 'Genre', 'Largest artist share', 'Share of genre recordings', percent=True), width='stretch')
        lowest, highest = summary.loc[summary['Artist names'].idxmin()], summary.loc[summary['Artist names'].idxmax()]
        st.caption(f"{lowest.Genre}: {lowest['Artist names']:,} artist names for {lowest.Songs:,} songs; "
                   f"{highest.Genre}: {highest['Artist names']:,} names for {highest.Songs:,} songs. Song-level balance does not imply artist-level balance.")
        st.dataframe(summary, hide_index=True, width='stretch', column_config={
            'Song share': st.column_config.NumberColumn(format='percent'),
            'Largest artist share': st.column_config.NumberColumn(format='percent')})


def creators(frame, artists, albums):
    with section('How concentrated are artists and albums?', expanded=True, explain=True,
                 help='Count songs per exact artist name and per (artist, album) pair. The cumulative curve sorts groups largest first. The diagonal shows equal contributions; a faster-rising curve shows concentration. Unknown names are excluded from the corresponding denominator.'):
        if artists.empty:
            st.info('Artist metadata is unavailable.')
            return
        a, b = st.columns(2)
        with a:
            st.markdown('**How many artists have only a few songs?**', help='Each bar counts artist names, not songs. Size bins show the long tail of creators represented by one or a few recordings.')
            sizes = metrics.artist_size_distribution(artists)
            st.altair_chart(charts.bars(sizes, 'Songs per artist', 'Artist names', 'Artist names', order=sizes['Songs per artist'].tolist()), width='stretch')
        with b:
            st.markdown('**How quickly do the largest groups cover the songs?**', help='X: fraction of artist or artist–album groups, sorted largest first. Y: fraction of known-group recordings they contain. Values are exact cumulative counts at displayed ranks; at most 211 ranks per curve are drawn.')
            curves = pd.concat([metrics.concentration(artists, 'Artists'), metrics.concentration(albums, 'Artist–album groups')])
            st.altair_chart(charts.concentration_curve(curves), width='stretch')
        singles = int(artists.Songs.eq(1).sum())
        share = artists.nlargest(10, 'Songs').Songs.sum() / artists.Songs.sum()
        st.caption(f"{singles:,} artist names have one song ({singles / len(artists):.1%} of names). "
                   f"The ten most frequent names contribute {share:.1%} of known-artist recordings.")
        with section('Largest artist and album groups', help='Exact counts show which creators or artist–album pairs dominate the sample.'):
            left, right = st.columns(2)
            left.dataframe(artists.nlargest(10, 'Songs'), hide_index=True, width='stretch')
            right.dataframe(albums.nlargest(10, 'Songs'), hide_index=True, width='stretch')


def annotations(tracks, frame):
    with section('How often do artists span primary genres?', explain=True,
                 help='For each pair of primary genres, form sets of supplied artist names and compute Jaccard overlap: shared names / names in either set. This measures creator overlap, not acoustic similarity. Hover shows shared and union counts. Self-comparisons are omitted to make the smaller between-genre overlaps visible; the colour scale ends at the largest observed between-genre overlap.'):
        known = frame[frame.Artist.ne('')]
        spans = known.groupby('Artist').Genre.nunique()
        multiple = spans[spans > 1]
        st.write(f'**{len(multiple):,} artist names** occur in more than one primary genre. '
                 f'They account for **{known.Artist.isin(multiple.index).mean():.1%}** of known-artist recordings.' if len(known) else 'Artist metadata is unavailable.')
        st.altair_chart(charts.heatmap(metrics.artist_overlap(frame), extra=['Shared artist names:Q', 'Artist names in union:Q'], exclude_diagonal=True), width='stretch')
        st.caption('Self-comparisons are blank; colours scale to the largest between-genre overlap. Genre labels do not create independent artist populations. This is why prediction analyses split by artist.')
    with section('What do secondary genre tags reveal?', explain=True,
                 help='Take supplied tags after the primary genre, deduplicate tags within each song, and select the 12 most frequent secondary tags across the catalogue. Cells show the fraction of each primary genre carrying that tag. These overlapping annotations are not independent labels; rows need not sum to 100%.'):
        cells = metrics.secondary_tags(tracks)
        tagged = sum(bool((t.genre_tags or ())[1:]) for t in tracks)
        st.write(f'**{tagged:,} of {len(tracks):,} songs ({tagged / len(tracks):.1%})** carry secondary genre tags.')
        if cells.empty:
            st.info('No secondary genre tags are available in this catalogue.')
        else:
            columns = cells.groupby('Column')['Tagged songs'].sum().sort_values(ascending=False).index.tolist()
            st.altair_chart(charts.heatmap(cells, extra=['Tagged songs:Q', 'Genre songs:Q'], columns=columns), width='stretch')
            st.caption('The same primary genre can contain several musical substyles; a single genre label hides this variation.')


def acoustic_analysis(explorer, frame):
    with section('How do acoustic properties vary within and across genres?', expanded=True, explain=True,
                 help='Use six raw descriptors from the existing handcrafted cache for every available recording. Join by stable track ID. Summaries show median, quartiles and 10th–90th percentiles in original units; missing or nonfinite values are omitted per feature. No embeddings, genre classifier, audio decoding or new feature extraction are involved.'):
        try:
            raw = acoustics.load(explorer.tracks, acoustics.cache_signature())
        except (OSError, ValueError) as exc:
            st.info(f'Cached acoustic descriptors are unavailable: {exc}')
            return
        data = frame.merge(raw, on='Track ID', how='inner', validate='one_to_one')
        summary = metrics.quantiles_by_genre(data, acoustics.FEATURES)
        st.caption(f'{len(data):,} cached recordings. Boxes = middle 50%; gold tick = median; whiskers = central 80%. All finite observations contribute; extremes remain in the CSV.')
        columns = st.columns(2)
        for i, (feature, (_, explanation)) in enumerate(acoustics.FEATURES.items()):
            with columns[i % 2]:
                st.markdown('**' + feature + '**', help=explanation)
                st.altair_chart(charts.acoustic_boxplots(summary, feature), width='stretch')
        st.caption('Read the overlap as well as the medians. These are descriptive distributions, not significance tests. Tempo estimates can confuse half and double rates; waveform amplitude is not perceptual loudness.')
        with section('Which acoustic measurements move together?', explain=True,
                     help='Compute pairwise Spearman rank correlation over all cached recordings, using finite complete pairs per cell. This captures monotonic associations without assuming linearity. Pooled genre composition can contribute to correlations; the chart does not establish causality or independent predictive value.'):
            metric_help('Spearman correlation')
            correlations = metrics.feature_correlations(data, acoustics.FEATURES)
            st.altair_chart(charts.heatmap(correlations, percent=False, extra=['Paired songs:Q']), width='stretch')
            off = correlations[correlations.Row.ne(correlations.Column)].dropna(subset=['Value'])
            if not off.empty:
                strongest = off.loc[off.Value.abs().idxmax()]
                st.caption(f"{strongest.Row} and {strongest.Column} have the strongest absolute rank association ({strongest.Value:+.2f}). Their overlap may contain partly redundant information; this does not establish causality.")
        with section('Inspect the joint acoustic distributions', explain=True,
                     help='A fixed random display sample of up to 2,000 recordings (seed 42) makes point overlap manageable. The same sample is reused for both axes; nonfinite pairs are then omitted. Full-catalogue summaries above do not use this subsample. Pan or zoom the plot; hover for source metadata.'):
            labels = list(acoustics.FEATURES)
            left, right = st.columns(2)
            x = left.selectbox('Horizontal attribute', labels, index=0, key='dataset_acoustic_x', help='Raw descriptor on the horizontal axis, in the units shown in the label.')
            y = right.selectbox('Vertical attribute', [label for label in labels if label != x], index=0, key='dataset_acoustic_y', help='Raw descriptor on the vertical axis. Different axes reveal overlap, outliers and associations within or across primary genres.')
            shown = data.sample(n=min(2000, len(data)), random_state=42).replace([np.inf, -np.inf], np.nan).dropna(subset=[x, y])
            st.altair_chart(charts.acoustic_scatter(shown, x, y), width='stretch')
            st.caption(f'{len(shown):,} displayed recordings; all values use original units.')
        st.download_button('Download raw acoustic measurements (CSV)', data.to_csv(index=False), 'dataset_acoustics.csv', mime='text/csv')


def quality(frame, source):
    with section('Preparation, excerpt lengths and missing metadata', explain=True,
                 help='Audit the usable catalogue against the source inventory. Preparation exclusions precede representation extraction. Durations refer to excerpts, not full songs. Metadata coverage describes supplied fields; annotations are never predicted or imputed here.'):
        if not source.empty:
            excluded = source[source.status.ne('valid')]
            st.write(f'{len(source):,} source recordings → {len(frame):,} usable recordings. {len(excluded):,} source exclusions.')
            if not excluded.empty:
                reasons = excluded.apply(metrics.exclusion_reason, axis=1).value_counts().rename_axis('Reason').reset_index(name='Recordings')
                st.dataframe(reasons, hide_index=True, width='stretch')
        else:
            st.info('Source inventory is unavailable; catalogue summaries still use the active manifest.')
        st.caption('Representation extraction can exclude additional recordings; comparisons align common track IDs.')
        left, right = st.columns(2)
        with left:
            metric_help('Excerpt duration')
            st.altair_chart(alt.Chart(frame).mark_bar(color=charts.BLUE).encode(
                x=alt.X('Duration (s):Q', bin=alt.Bin(maxbins=20), title='Excerpt duration (seconds)'),
                y=alt.Y('count():Q', title='Recordings', axis=alt.Axis(tickCount=5)),
                tooltip=[alt.Tooltip('count():Q', title='Recordings')]).properties(height=220), width='stretch')
            st.caption(f"Duration: median {frame['Duration (s)'].median():.2f} s, range {frame['Duration (s)'].min():.2f}–{frame['Duration (s)'].max():.2f} s.")
        with right:
            metric_help('Metadata coverage')
            st.dataframe(metrics.completeness(frame), hide_index=True, width='stretch',
                         column_config={'Present': st.column_config.NumberColumn(format='percent')})
        licences = frame.groupby('Licence').size().rename('Recordings').reset_index().sort_values('Recordings', ascending=False)
        st.markdown('**Supplied licence metadata**', help='Exact source licence strings and counts, including version and jurisdiction variants. This table preserves the source text rather than inferring licence equivalence.')
        st.dataframe(licences, hide_index=True, width='stretch', height=230)
