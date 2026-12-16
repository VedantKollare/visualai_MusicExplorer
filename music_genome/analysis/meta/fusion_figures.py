"""Plot fixed spectrogram fusion teams and the extended disagreement study."""
from matplotlib.figure import Figure

from music_genome.settings import ROOT

LABELS = {'stft_pca': 'STFT + PCA', 'mel_pca': 'Mel + PCA', 'cqt_pca': 'CQT + PCA',
          'CLAP': 'CLAP', 'Handcrafted': 'Handcrafted'}
METHODS = {'concat': 'Joined vectors', 'rrf': 'Rank fusion'}
COLORS = {'concat': '#287fbe', 'rrf': '#d87535'}


def render(report):
    """Use the same clean gallery and query-bootstrap intervals for all plotted teams."""
    folder = ROOT / 'docs/images'
    rows = [(LABELS[name], report['singles'][name], '#697786')
            for name in ['stft_pca', 'mel_pca', 'cqt_pca', 'Handcrafted']]
    for row in report['fusion']:
        team = '3 spectrograms + Handcrafted' if row['team'].endswith('Handcrafted') else '3 spectrograms'
        rows.append((METHODS[row['method']] + ' · ' + team, row['p_at_10'], COLORS[row['method']]))
    figure = Figure(figsize=(11, 5), layout='constrained')
    axis = figure.subplots()
    for y, (label, value, color) in enumerate(rows):
        mean, (low, high) = value['mean'], value['ci95']
        axis.errorbar(mean, y, xerr=[[mean-low], [high-mean]], fmt='o', color=color, capsize=3, markersize=7)
        axis.annotate(f' {mean:.3f}', (high, y), va='center', fontsize=9)
    axis.set_yticks(range(len(rows)), [r[0] for r in rows])
    axis.set_xlim(max(0, report['chance'] - .02), max(row[1]['ci95'][1] for row in rows) + .025)
    axis.invert_yaxis()
    axis.axvline(report['chance'], color='#7c8896', linestyle='--', label='Random eligible song')
    axis.set_xlabel('Genre precision@10 · self and same-artist songs excluded')
    axis.set_title(f'Spectrogram fusion versus its components · {report["tracks"]:,} query songs')
    axis.grid(axis='x', alpha=.2)
    axis.legend(loc='lower right', frameon=False)
    figure.savefig(folder / 'meta_q3_spectrogram_fusion.png', dpi=150)

    figure = Figure(figsize=(12, 5), layout='constrained')
    axes = figure.subplots(1, 2, sharey=True)
    for axis, method in zip(axes, METHODS):
        data = report['disagreement'][method]
        pairs = [r for r in data['teams'] if r['size'] == 2]
        axis.scatter([r['disagreement'] for r in pairs], [r['gain']['mean'] for r in pairs],
                     s=35, alpha=.7, color='#8794a3', label='Individual-space pairs')
        for row in data['teams']:
            if row['size'] < 3:
                continue
            label = '3 spectrograms' if row['size'] == 3 else '3 spectrograms + Handcrafted'
            stat = row['gain']
            color = '#287fbe' if row['size'] == 3 else '#d87535'
            axis.errorbar(row['disagreement'], stat['mean'],
                yerr=[[stat['mean']-stat['ci95'][0]], [stat['ci95'][1]-stat['mean']]],
                fmt='D', color=color, capsize=3, markersize=8, label=label)
        incremental = data['spectrograms_vs_handcrafted']
        axis.scatter(incremental['disagreement'], incremental['gain']['mean'], marker='*', s=150,
                     color='#845cb0', label='3-space recommender + Handcrafted')
        axis.axhline(0, color='#7c8896', linewidth=1)
        axis.set_xlabel('Disagreement · 1 − mean top-10 Jaccard overlap')
        axis.set_title(METHODS[method])
        axis.grid(axis='y', alpha=.2)
    axes[0].set_ylabel('Genre precision@10 gain over the better component')
    handles, labels = axes[0].get_legend_handles_labels()
    figure.legend(handles, labels, loc='outside lower center', ncols=2, frameon=False)
    figure.savefig(folder / 'meta_q3_disagreement_extended.png', dpi=150)
