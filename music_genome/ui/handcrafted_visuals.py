"""Interactive fingerprints from the same descriptor values used for retrieval."""
import altair as alt
import numpy as np
import pandas as pd

from music_genome import handcrafted as hc


def fingerprint_rows(values, raw, missing):
    """Preserve actual values on hover; clip only the colour to the shared display scale."""
    rows = []
    for group, indices in hc.group_indices().items():
        for position, index in enumerate(indices):
            rows.append({'Group': f'{group.title()} · {len(indices)}', 'Descriptor': hc.FEATURE_NAMES[index],
                'Start': position / len(indices), 'End': (position + 1) / len(indices),
                'Standardized value': float(values[index]), 'Colour': float(np.clip(values[index], -3, 3)),
                'Raw value': None if missing[index] else float(raw[index]), 'Unit': hc.unit_of(hc.FEATURE_NAMES[index]),
                'Status': 'Median-imputed' if missing[index] else 'Measured'})
    return pd.DataFrame(rows)


def fingerprint_chart(frame):
    """Six equal-height bands make short descriptor groups as legible as long ones."""
    hover = alt.selection_point(fields=['Descriptor'], on='pointerover', clear='pointerout', empty=False)
    return alt.Chart(frame).mark_rect(strokeWidth=1, cornerRadius=2).encode(
        x=alt.X('Start:Q', title=None, axis=None, scale=alt.Scale(domain=[0, 1])), x2='End:Q',
        y=alt.Y('Group:N', title=None, sort=list(dict.fromkeys(frame.Group)),
                axis=alt.Axis(ticks=False, domain=False, labelPadding=12, labelLimit=170),
                scale=alt.Scale(paddingInner=.22, paddingOuter=.05)),
        color=alt.condition(alt.datum.Status == 'Median-imputed', alt.value('#687586'),
            alt.Color('Colour:Q', title='Standardized value',
                scale=alt.Scale(domain=[-3, 0, 3], range=['#91b8c8', '#26363d', '#d99984']),
                legend=alt.Legend(orient='bottom', values=[-3, 0, 3], gradientLength=220))),
        stroke=alt.condition(hover, alt.value('#f0f5fa'), alt.value('#101824')),
        tooltip=['Descriptor:N', alt.Tooltip('Raw value:Q', format='.4g'), 'Unit:N',
                 alt.Tooltip('Standardized value:Q', format='+.3f'), 'Status:N']
    ).add_params(hover).properties(background='transparent', height=alt.Step(30),
        autosize=alt.AutoSizeParams(type='fit-x', contains='padding')).configure_view(stroke=None)


def contribution_chart(parts):
    """Show the six additive contributions, with the exact distance on hover."""
    frame = pd.DataFrame([{'Group': name.title(), 'Contribution': value} for name, value in parts.items()])
    return alt.Chart(frame).mark_bar(color='#a6d4b8', cornerRadiusEnd=3, size=12).encode(
        y=alt.Y('Group:N', sort=[g.title() for g in hc.GROUPS], title=None),
        x=alt.X('Contribution:Q', title='Weighted distance contribution', axis=alt.Axis(tickCount=3)),
        tooltip=['Group:N', alt.Tooltip('Contribution:Q', format='.4f')]
    ).properties(background='transparent', height=alt.Step(24), autosize=alt.AutoSizeParams(type='fit-x', contains='padding')).configure_view(stroke=None)
