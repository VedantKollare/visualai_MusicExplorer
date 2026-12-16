from music_genome.ui import palette
"""Native heatmaps from the exact saved meta-analysis measurements."""
import altair as alt
import pandas as pd


def agreement_cells(report, metric):
    """Keep both matrix directions aligned to the same five representation labels."""
    rows = []
    for first in report['spaces']:
        for second in report['spaces']:
            if first == second:
                stat = {'mean': 1., 'ci95': [1., 1.]}
            else:
                pair = report['agreement']['pairs'].get(first+'|'+second)
                if pair is None:
                    pair = report['agreement']['pairs'][second+'|'+first]
                stat = pair[metric]
            rows.append({'Row': report['labels'][first], 'Column': report['labels'][second],
                         'Value': stat['mean'], 'Lower': stat['ci95'][0], 'Upper': stat['ci95'][1]})
    return pd.DataFrame(rows)


def attribute_cells(report):
    """Use the recorded signed correlations and query-bootstrap intervals."""
    rows = []
    for space in report['spaces']:
        for aspect in report['agreement']['aspects']:
            stat = report['agreement']['notices'][space][aspect]
            rows.append({'Row': report['labels'][space], 'Column': aspect,
                         'Value': stat['mean'], 'Lower': stat['ci95'][0], 'Upper': stat['ci95'][1]})
    return pd.DataFrame(rows)


def heatmap(frame, title, row_order, column_order, signed=False):
    """Share fixed metric scales and expose exact values and intervals on hover."""
    scale = palette.diverging() if signed else palette.sequential()
    metric = 'Spearman correlation' if signed else 'Top-10 Jaccard overlap'
    base = alt.Chart(frame).encode(
        x=alt.X('Column:N', title='Musical attribute' if title=='Musical attributes' else 'Compared representation',
                sort=column_order, axis=alt.Axis(labelAngle=-30)),
        y=alt.Y('Row:N', title='Representation', sort=row_order,
                scale=alt.Scale(paddingInner=.04, paddingOuter=.02)),
        tooltip=['Row:N', 'Column:N', alt.Tooltip('Value:Q', title=metric, format='.3f'),
                 alt.Tooltip('Lower:Q', title='95% lower', format='.3f'),
                 alt.Tooltip('Upper:Q', title='95% upper', format='.3f')])
    cells = base.mark_rect().encode(color=alt.Color('Value:Q', title=metric, scale=scale,
                                                  legend=alt.Legend(orient='bottom')))
    labels = base.mark_text(fontSize=11).encode(text=alt.Text('Value:Q', format='.2f'),
        color=alt.condition('abs(datum.Value) > 0.6' if signed else 'datum.Value > 0.43', alt.value('#07100c'), alt.value('#ffffff')))
    # Fit width only so axes and legends cannot consume the categorical row height.
    return (cells + labels).properties(
        background='transparent', height=alt.Step(40),
        autosize=alt.AutoSizeParams(type='fit-x', contains='padding'))


def fusion_rows(report):
    """Read the eight published estimates and their measured confidence intervals."""
    labels = {'stft_pca': 'STFT + PCA', 'mel_pca': 'Mel + PCA',
              'cqt_pca': 'CQT + PCA', 'Handcrafted': 'Handcrafted'}
    rows = []
    for name, label in labels.items():
        stat = report['singles'][name]
        rows.append({'Comparison': label, 'Method': 'Single representation',
                     'Mean': stat['mean'], 'Lower': stat['ci95'][0], 'Upper': stat['ci95'][1]})
    for result in report['fusion']:
        method = {'concat': 'Joined vectors', 'rrf': 'Rank fusion'}[result['method']]
        team = '3 spectrograms' + (' + Handcrafted' if result['team'].endswith('Handcrafted') else '')
        stat = result['p_at_10']
        rows.append({'Comparison': method + ' · ' + team, 'Method': method,
                     'Mean': stat['mean'], 'Lower': stat['ci95'][0], 'Upper': stat['ci95'][1]})
    return pd.DataFrame(rows)


def fusion_comparison(report):
    """Native point-and-interval chart with exact hover values and the chance baseline."""
    return interval_comparison(fusion_rows(report), report['chance'], 'Spectrogram fusion versus its components')


def original_fusion_comparison(report):
    """Plot the full-catalog and artist-held-out results from their exact estimates."""
    return interval_comparison(pd.DataFrame(report['rows']), report['chance'], 'Single spaces versus fusion')


def interval_comparison(frame, baseline, title):
    """Share point, interval, tooltip and responsive layout across fusion comparisons."""
    limits = [max(0, baseline - .02), float(frame.Upper.max()) + .025]
    base = alt.Chart(frame).encode(
        y=alt.Y('Comparison:N', title=None, sort=frame.Comparison.tolist(),
                axis=alt.Axis(labelLimit=390, labelPadding=10)),
        color=alt.Color('Method:N', title=None,
            scale=alt.Scale(domain=['Single representation', 'Joined vectors', 'Rank fusion'],
                            range=['#9eacbb', '#91b8c8', '#d99984']),
            legend=alt.Legend(orient='bottom')),
        tooltip=['Comparison:N', 'Method:N', alt.Tooltip('Mean:Q', title='Genre precision@10', format='.4f'),
                 alt.Tooltip('Lower:Q', title='95% lower', format='.4f'),
                 alt.Tooltip('Upper:Q', title='95% upper', format='.4f')])
    interval = base.mark_rule(strokeWidth=2).encode(
        x=alt.X('Lower:Q', title='Genre precision@10 · self and same-artist matches excluded',
                scale=alt.Scale(domain=limits, zero=False, nice=False), axis=alt.Axis(format='.0%', tickCount=7)), x2='Upper:Q')
    lower = base.mark_tick(orient='vertical', thickness=2, size=10).encode(x='Lower:Q')
    upper = base.mark_tick(orient='vertical', thickness=2, size=10).encode(x='Upper:Q')
    points = base.mark_point(filled=True, size=95).encode(x='Mean:Q')
    values = base.mark_text(align='left', dx=9, fontSize=12).encode(
        x='Upper:Q', text=alt.Text('Mean:Q', format='.1%'), color=alt.value('#dce4ef'))
    chance = alt.Chart(pd.DataFrame({'Chance': [baseline]})).mark_rule(
        color='#9eacbb', strokeDash=[6, 4]).encode(
        x='Chance:Q', tooltip=[alt.Tooltip('Chance:Q', title='Random baseline', format='.4f')])
    return (chance + interval + lower + upper + points + values).properties(
        background='transparent', height=alt.Step(34),
        autosize=alt.AutoSizeParams(type='fit-x', contains='padding'))
