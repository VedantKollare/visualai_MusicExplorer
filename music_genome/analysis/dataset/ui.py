"""Metadata-only exploratory analysis of the active dataset."""
import altair as alt
import pandas as pd
import streamlit as st

from music_genome.settings import DATA
from music_genome.ui.help import section, metric_help
from .metrics import recordings, inventory, completeness, exclusion_reason


def render(explorer):
    frame = recordings(explorer.tracks)
    source = inventory(DATA / 'inventory.csv')
    known_artists = frame[frame.Artist.ne('')]
    artist_counts = known_artists.groupby('Artist').size().sort_values(ascending=False).rename('Recordings').reset_index()
    st.subheader('Dataset EDA')
    st.caption('Measured from the active manifest and source inventory. These charts use metadata only.')
    first, second, third = st.columns(3)
    first.metric('Usable recordings', f'{len(frame):,}', help='Rows in the prepared manifest, after the source licence, decoding and silence checks.')
    second.metric('Distinct artist names', f'{len(artist_counts):,}', help='Unique nonempty supplied artist names. This counts names rather than verified performer identities.')
    third.metric('Median excerpt duration', f"{frame['Duration (s)'].median():.2f} s", help='Median duration of the actual excerpt used by feature extractors, before extractor-specific padding.')

    with section('Genre balance', expanded=True, help='Count usable recordings by their first supplied genre tag. If the complete source inventory is present, compare source and usable counts directly.'):
        genres = frame.groupby('Genre').size().rename('Recordings').reset_index()
        genres['Catalog'] = 'Usable'
        if not source.empty:
            original = source.groupby('genre_top').size().rename('Recordings').reset_index().rename(columns={'genre_top':'Genre'})
            original['Catalog'] = 'Source'
            genres = pd.concat([original, genres], ignore_index=True)
        metric_help('Recording count')
        st.altair_chart(alt.Chart(genres).mark_bar().encode(
            y=alt.Y('Genre:N',title='Primary genre'), x=alt.X('Recordings:Q',title='Recordings'),
            yOffset='Catalog:N', color=alt.Color('Catalog:N',scale=alt.Scale(range=['#8192a7','#71c7b3']),legend=alt.Legend(orient='bottom')),
            tooltip=['Genre:N','Catalog:N','Recordings:Q']).properties(height=320), width='stretch')
        usable_counts = genres[genres.Catalog.eq('Usable')].Recordings
        st.caption(f'Usable genre sizes range from {usable_counts.min():,} to {usable_counts.max():,} recordings.')

    with section('Artist concentration', expanded=True, help='Group recordings by the exact supplied artist name. The cumulative curve sorts names from most to fewest recordings and uses recordings with known artist names as its denominator.'):
        if artist_counts.empty:
            st.info('Artist metadata is unavailable.')
        else:
            top = artist_counts.head(15)
            left, right = st.columns(2)
            with left:
                metric_help('Recording count')
                st.altair_chart(alt.Chart(top).mark_bar(color='#6eb6df').encode(
                    y=alt.Y('Artist:N',sort='-x',title='Artist name',axis=alt.Axis(labelLimit=190)),
                    x=alt.X('Recordings:Q',title='Recordings'),tooltip=['Artist:N','Recordings:Q']).properties(height=360),width='stretch')
            with right:
                curve = artist_counts.copy()
                curve['Rank'] = range(1,len(curve)+1)
                curve['Share'] = curve.Recordings.cumsum()/curve.Recordings.sum()
                metric_help('Artist concentration')
                st.altair_chart(alt.Chart(curve).mark_line(color='#71c7b3').encode(
                    x=alt.X('Rank:Q',title='Artist-name rank (most recordings first)'),
                    y=alt.Y('Share:Q',title='Cumulative share of known-artist recordings',axis=alt.Axis(format='%')),
                    tooltip=['Artist:N','Recordings:Q','Rank:Q',alt.Tooltip('Share:Q',format='.1%')]).properties(height=360),width='stretch')
            share = top.head(10).Recordings.sum()/len(known_artists)
            st.caption(f'The ten most frequent artist names account for {share:.1%} of recordings. Artist-disjoint analyses keep an artist’s recordings in the same split.')

    with section('Excerpt duration', help='Histogram of the prepared excerpt duration in seconds. Extractors may pad or window these excerpts differently; this plot reports the source duration entering that processing.'):
        metric_help('Excerpt duration')
        st.altair_chart(alt.Chart(frame).mark_bar(color='#6eb6df').encode(
            x=alt.X('Duration (s):Q',bin=alt.Bin(maxbins=25),title='Excerpt duration (seconds)'),
            y=alt.Y('count():Q',title='Recordings'),tooltip=[alt.Tooltip('count():Q',title='Recordings')]).properties(height=280),width='stretch')
        st.caption(f"Prepared excerpts span {frame['Duration (s)'].min():.2f}–{frame['Duration (s)'].max():.2f} seconds.")

    with section('Metadata coverage', help='Fraction of usable recordings with a nonempty supplied field. Unknown genre, instrument and mood fields remain missing; no predictions are used to fill these annotations.'):
        metric_help('Metadata coverage')
        st.altair_chart(alt.Chart(completeness(frame)).mark_bar(color='#71c7b3').encode(
            y=alt.Y('Field:N',title='Metadata field'),
            x=alt.X('Present:Q',title='Recordings with supplied metadata',scale=alt.Scale(domain=[0,1]),axis=alt.Axis(format='%')),
            tooltip=['Field:N',alt.Tooltip('Present:Q',format='.1%'),'Missing:Q']).properties(height=220),width='stretch')
        licences = frame.groupby('Licence').size().rename('Recordings').reset_index()
        metric_help('Recording count')
        st.altair_chart(alt.Chart(licences).mark_bar(color='#6eb6df').encode(
            y=alt.Y('Licence:N',sort='-x',title='Source licence',axis=alt.Axis(labelLimit=420)),
            x=alt.X('Recordings:Q',title='Recordings'),tooltip=['Licence:N','Recordings:Q']).properties(height=alt.Step(30),autosize=alt.AutoSizeParams(type='fit-x',contains='padding')),width='stretch')

    with section('Preparation exclusions', help='Counts come from the full source inventory. Missing licences, decoding failures and silent excerpts are explicit preparation exclusions. Later representation-specific extraction failures are separate from this catalog filtering.'):
        if source.empty:
            st.info('The source inventory is unavailable in this installation.')
        else:
            excluded = source[source.status.ne('valid')]
            if excluded.empty:
                st.info('No catalog exclusions were recorded.')
            else:
                reasons = excluded.apply(exclusion_reason,axis=1).value_counts().rename_axis('Reason').reset_index(name='Recordings')
                metric_help('Recording count')
                st.altair_chart(alt.Chart(reasons).mark_bar(color='#e49d68').encode(
                    y=alt.Y('Reason:N',title='Exclusion reason'),x=alt.X('Recordings:Q',title='Source recordings excluded'),
                    tooltip=['Reason:N','Recordings:Q']).properties(height=180),width='stretch')
                st.caption('Spectrogram extraction separately excludes one near-silent recording from the usable catalog. Representation comparisons align the common track IDs.')
    st.download_button('Download catalog metadata (CSV)',frame.to_csv(index=False),'dataset_metadata.csv',mime='text/csv')
