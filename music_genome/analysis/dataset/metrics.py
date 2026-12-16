"""Describe the catalog using supplied metadata and preparation inventory."""
from pathlib import Path
import pandas as pd


def recordings(tracks):
    """Keep unknown fields empty and duration tied to the prepared excerpt."""
    return pd.DataFrame([{'Track ID': t.track_id, 'Title': t.title, 'Artist': t.artist.strip(),
        'Album': t.album, 'Genre': (t.genre_tags or ('Unknown',))[0],
        'Duration (s)': t.excerpt_duration_s, 'Licence': t.licence,
        'Instrument tags': bool(t.instrument_tags), 'Mood tags': bool(t.mood_tags)} for t in tracks])


def inventory(path):
    """Read the full source inventory when supplied, including excluded rows."""
    return pd.read_csv(path, keep_default_na=False) if Path(path).is_file() else pd.DataFrame()


def exclusion_reason(row):
    """Group explicit preparation failures without inferring new audio properties."""
    if row['status'] == 'valid':
        return 'Usable'
    error = row['error'].casefold()
    if 'licence' in error or 'license' in error:
        return 'Missing licence'
    if 'silent' in error:
        return 'Silent excerpt'
    if 'decode' in error:
        return 'Decode failure'
    return 'Other exclusion'


def completeness(frame):
    """Share of usable recordings with each supplied field populated."""
    fields = ['Title', 'Artist', 'Album', 'Genre', 'Instrument tags', 'Mood tags']
    rows = []
    for field in fields:
        present = frame[field] if field.endswith('tags') else frame[field].str.strip().ne('')
        if field == 'Genre':
            present &= frame[field].ne('Unknown')
        rows.append({'Field': field, 'Present': float(present.mean()), 'Missing': int((~present).sum())})
    return pd.DataFrame(rows)


def genre_summary(frame, source=None):
    """Compare song balance with distinct creators and concentration within each genre."""
    rows = []
    for genre, group in frame.groupby('Genre'):
        artists = group.loc[group.Artist.ne(''), 'Artist'].value_counts()
        albums = group[group.Artist.ne('') & group.Album.str.strip().ne('')].groupby(['Artist', 'Album']).size()
        rows.append({'Genre': genre, 'Songs': len(group), 'Song share': len(group) / len(frame),
                     'Artist names': len(artists), 'Artist–album groups': len(albums),
                     'Largest artist share': artists.max() / len(group) if len(artists) else float('nan')})
    result = pd.DataFrame(rows)
    if source is not None and not source.empty:
        counts = source.groupby('genre_top').size()
        result['Source songs'] = result.Genre.map(counts)
        result['Excluded songs'] = result['Source songs'] - result.Songs
    return result


def entity_counts(frame, kind):
    """Use supplied names, pairing artist and album to avoid unrelated title collisions."""
    known = frame[frame.Artist.ne('')]
    if kind == 'Artist':
        return known.groupby('Artist').size().rename('Songs').reset_index()
    return known[known.Album.str.strip().ne('')].groupby(['Artist', 'Album']).size().rename('Songs').reset_index()


def concentration(counts, kind):
    """Cumulative song share from largest to smallest group, including the origin."""
    ordered = counts.Songs.sort_values(ascending=False).reset_index(drop=True)
    if ordered.empty:
        return pd.DataFrame(columns=['Group', 'Group share', 'Song share', 'Groups'])
    import numpy as np
    n = len(ordered)
    ranks = sorted(set(range(min(10, n) + 1)) | set(np.linspace(0, n, min(201, n + 1), dtype=int)))
    shares = [0., *(ordered.cumsum() / ordered.sum())]
    return pd.DataFrame({'Group': kind, 'Group share': [r / n for r in ranks],
                         'Song share': [shares[r] for r in ranks], 'Groups': ranks})


def artist_size_distribution(counts):
    """Count artist names by catalogue size, keeping empty bins for comparison."""
    bins = pd.cut(counts.Songs, bins=[0, 1, 4, 9, 19, 49, float('inf')],
                  labels=['1', '2–4', '5–9', '10–19', '20–49', '50+'])
    return bins.value_counts(sort=False).rename_axis('Songs per artist').reset_index(name='Artist names')


def artist_overlap(frame):
    """Jaccard overlap of distinct artist-name sets, not the genre labels of individual songs."""
    sets = {genre: set(group.loc[group.Artist.ne(''), 'Artist']) for genre, group in frame.groupby('Genre')}
    rows = []
    for first, a in sets.items():
        for second, b in sets.items():
            rows.append({'Row': first, 'Column': second, 'Value': len(a & b) / len(a | b) if a | b else float('nan'),
                         'Shared artist names': len(a & b), 'Artist names in union': len(a | b)})
    return pd.DataFrame(rows)


def secondary_tags(tracks, limit=12):
    """Within-primary-genre prevalence of the most frequent secondary tags; count each tag once per song."""
    rows = [{'Track ID': t.track_id, 'Genre': (t.genre_tags or ('Unknown',))[0], 'Tag': tag}
            for t in tracks for tag in sorted(set((t.genre_tags or ())[1:]) - set((t.genre_tags or ())[:1]))]
    tagged = pd.DataFrame(rows, columns=['Track ID', 'Genre', 'Tag'])
    counts = tagged.Tag.value_counts().head(limit)
    denominators = recordings(tracks).groupby('Genre').size()
    cells = []
    for genre, n in denominators.items():
        for tag in counts.index:
            matched = int(((tagged.Genre == genre) & (tagged.Tag == tag)).sum())
            cells.append({'Row': genre, 'Column': tag, 'Value': matched / n, 'Tagged songs': matched, 'Genre songs': int(n)})
    return pd.DataFrame(cells, columns=['Row', 'Column', 'Value', 'Tagged songs', 'Genre songs'])


def quantiles_by_genre(frame, features):
    """Keep raw units and finite values; no imputation, clipping or fitted scaling."""
    import numpy as np
    rows = []
    for genre, group in frame.groupby('Genre'):
        for label in features:
            values = group[label].replace([np.inf, -np.inf], np.nan).dropna()
            if values.empty:
                continue
            q = values.quantile([.1, .25, .5, .75, .9]).tolist()
            rows.append(dict(zip(['P10', 'Q1', 'Median', 'Q3', 'P90'], q),
                             Genre=genre, Feature=label, Songs=len(values)))
    return pd.DataFrame(rows)


def feature_correlations(frame, features):
    """Pairwise Spearman correlations and the actual complete-pair counts."""
    import numpy as np
    data = frame[list(features)].replace([np.inf, -np.inf], np.nan)
    corr = data.corr(method='spearman')
    return pd.DataFrame([{'Row': a, 'Column': b, 'Value': corr.loc[a, b],
                          'Paired songs': int(data[[a, b]].dropna().shape[0])}
                         for a in features for b in features])
