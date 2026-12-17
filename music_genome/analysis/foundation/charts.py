"""Small labelled charts shared by all foundation studies."""
from music_genome.ui import palette
import altair as alt
import pandas as pd
import streamlit as st
from music_genome.ui.help import metric_help


def plot(frame, x, y, x_label, y_label, kind="line", color=None):
    chart = alt.Chart(frame)
    chart = chart.mark_bar() if kind == "bar" else chart.mark_line(point=True)
    encoding = dict(x=alt.X(x, title=x_label), y=alt.Y(y, title=y_label), tooltip=list(frame.columns))
    if color: encoding['color'] = alt.Color(color, title="Series")
    metric_help("Route position", "Cosine similarity")
    st.altair_chart(chart.encode(**encoding), width="stretch")


def heatmap(values, genres, title, normalise=False):
    import numpy as np
    array = np.asarray(values,dtype=float)
    if normalise:
        array = np.divide(array,array.sum(1,keepdims=True),out=np.zeros_like(array),where=array.sum(1,keepdims=True)>0)
    frame = pd.DataFrame(array,index=genres,columns=genres).rename_axis('Source genre').reset_index().melt('Source genre',var_name='Candidate genre',value_name='Value')
    st.caption(title)
    metric_help("Confusion fraction" if normalise else "Mean audio–text cosine")
    st.altair_chart(alt.Chart(frame).mark_rect().encode(
        x=alt.X('Candidate genre:N', title='Predicted genre' if normalise else 'Genre in the text prompt'),
        y=alt.Y('Source genre:N', title='Audio recording’s source genre'),
        color=alt.Color('Value:Q', title='Fraction of source genre' if normalise else 'Mean audio–text cosine',scale=palette.sequential() if normalise else palette.diverging()),
        tooltip=['Source genre','Candidate genre',alt.Tooltip('Value:Q',format='.3f')]),width="stretch")


def genre_predictions(probe, genre):
    """Show one true-genre row of saved confusion counts, without refitting."""
    counts = probe['confusion'][probe['genres'].index(genre)]
    total = sum(counts)
    st.markdown(f'**Predictions for held-out {genre} songs**')
    if not total:
        st.info('This genre has no recordings in the held-out test split.')
        return
    correct = counts[probe['genres'].index(genre)]
    st.metric('Genre recall', f'{correct/total:.1%}',
        help='Correct predictions for this true genre divided by all held-out recordings of this genre. Each genre contributes one such recall value to balanced accuracy.')
    frame = pd.DataFrame({'Predicted genre':probe['genres'], 'Test recordings':counts,
                          'Share':[count/total for count in counts]})
    st.altair_chart(alt.Chart(frame).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X('Share:Q',title=f'Share of held-out {genre} recordings',scale=alt.Scale(domain=[0,1]),axis=alt.Axis(format='%',tickCount=6)),
        y=alt.Y('Predicted genre:N',title='Predicted genre',sort='-x'),
        color=alt.condition(alt.datum['Predicted genre']==genre,alt.value(palette.SAGE),alt.value(palette.BLUE)),
        tooltip=['Predicted genre','Test recordings',alt.Tooltip('Share:Q',format='.1%')]
    ).properties(height=220),width='stretch')
    st.caption(f'{total:,} test recordings. Sage marks correct genre predictions; the other bars show confusions with other genres.')
