from music_genome.ui import palette
"""Small native charts for catalogue composition and cached acoustic measurements."""
import math
import altair as alt

BLUE, GREEN, GOLD = '#91b8c8', '#a6d4b8', '#ddc49a'


def bars(frame, label, value, title, percent=False, order=None):
    """Show exact values with a restrained number of axis ticks."""
    peak = float(frame[value].max())
    limit = peak * 1.18 if math.isfinite(peak) and peak > 0 else 1
    base = alt.Chart(frame).encode(
        y=alt.Y(label + ':N', sort=order or '-x', title=None, axis=alt.Axis(labelLimit=180)),
        x=alt.X(value + ':Q', title=title, scale=alt.Scale(domain=[0, limit]), axis=alt.Axis(format='.0%' if percent else ',d', tickCount=5)),
        tooltip=[label + ':N', alt.Tooltip(value + ':Q', format='.1%' if percent else ',d')])
    plot = base.mark_bar(color=GREEN if percent else BLUE, size=17, cornerRadiusEnd=3)
    labels = base.mark_text(align='left', dx=5, color='#dce4ef').encode(
        text=alt.Text(value + ':Q', format='.1%' if percent else ',d'))
    return (plot + labels).properties(height=alt.Step(32),
        autosize=alt.AutoSizeParams(type='fit-x', contains='padding')).configure_view(stroke=None)


def concentration_curve(frame):
    """Compare how quickly large artist and album groups account for the recordings."""
    curve = alt.Chart(frame).mark_line(strokeWidth=2).encode(
        x=alt.X('Group share:Q', title='Top share of groups (largest first)', axis=alt.Axis(format='%', tickCount=5)),
        y=alt.Y('Song share:Q', title='Cumulative share of recordings', scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format='%')),
        color=alt.Color('Group:N', title=None, scale=alt.Scale(range=[BLUE, GREEN]), legend=alt.Legend(orient='bottom')),
        tooltip=['Group:N', alt.Tooltip('Group share:Q', format='.1%'), alt.Tooltip('Song share:Q', format='.1%'), 'Groups:Q'])
    uniform = alt.Chart({'values': [{'x': 0, 'y': 0}, {'x': 1, 'y': 1}]}).mark_line(
        color='#8a94a6', strokeDash=[4, 4]).encode(x='x:Q', y='y:Q')
    return (curve + uniform).properties(height=280).configure_view(stroke=None)


def heatmap(frame, percent=True, extra=(), columns=None, exclude_diagonal=False):
    """Use fixed metric scales, readable cells and exact count tooltips."""
    if exclude_diagonal:
        frame = frame[frame.Row.ne(frame.Column)]
    upper = max(float(frame.Value.max()), .001) if exclude_diagonal and not frame.empty else 1
    base = alt.Chart(frame).encode(
        x=alt.X('Column:N', sort=columns, title=None, axis=alt.Axis(labelAngle=-35, labelLimit=180)),
        y=alt.Y('Row:N', title=None),
        tooltip=['Row:N', 'Column:N', alt.Tooltip('Value:Q', format='.1%' if percent else '.3f'), *extra])
    cells = base.mark_rect().encode(color=alt.Color('Value:Q', title='Share' if percent else 'Spearman correlation',
        scale=palette.sequential((0, upper)) if percent else palette.diverging(),
        legend=alt.Legend(orient='bottom', format='.0%' if percent else '.1f')))
    labels = base.mark_text(fontSize=11).encode(text=alt.Text('Value:Q', format='.1%' if percent else '.2f'),
        color=alt.condition(f'abs(datum.Value) > {upper * (.43 if percent else .6)}', alt.value('#07100c'), alt.value('#ffffff')))
    return (cells + labels).properties(height=alt.Step(34),
        autosize=alt.AutoSizeParams(type='fit-x', contains='padding')).configure_view(stroke=None)


def acoustic_boxplots(frame, feature):
    """Show the middle half and central 80% without letting extreme points dominate."""
    base = alt.Chart(frame[frame.Feature.eq(feature)]).encode(
        y=alt.Y('Genre:N', title=None, axis=alt.Axis(labelLimit=140)),
        tooltip=['Genre:N', 'Songs:Q', *[alt.Tooltip(v + ':Q', format='.3g') for v in ['P10', 'Q1', 'Median', 'Q3', 'P90']]])
    whiskers = base.mark_rule(color=BLUE).encode(x=alt.X('P10:Q', title=feature, scale=alt.Scale(zero=False),
        axis=alt.Axis(tickCount=5)), x2='P90:Q')
    boxes = base.mark_bar(size=14, color=BLUE, opacity=.5).encode(x='Q1:Q', x2='Q3:Q')
    medians = base.mark_tick(color=GOLD, thickness=3, size=19).encode(x='Median:Q')
    return (whiskers + boxes + medians).properties(height=alt.Step(29),
        autosize=alt.AutoSizeParams(type='fit-x', contains='padding')).configure_view(stroke=None)


def acoustic_scatter(frame, x, y):
    """The caller supplies a fixed, explicitly labelled display sample."""
    return alt.Chart(frame).mark_circle(size=24, opacity=.45).encode(
        x=alt.X(x + ':Q', title=x, scale=alt.Scale(zero=False), axis=alt.Axis(tickCount=6)),
        y=alt.Y(y + ':Q', title=y, scale=alt.Scale(zero=False), axis=alt.Axis(tickCount=6)),
        color=alt.Color('Genre:N', title='Primary genre', legend=alt.Legend(orient='bottom', columns=4)),
        tooltip=['Title:N', 'Artist:N', 'Genre:N', alt.Tooltip(x + ':Q', format='.3g'), alt.Tooltip(y + ':Q', format='.3g')]
    ).properties(height=360).interactive()
