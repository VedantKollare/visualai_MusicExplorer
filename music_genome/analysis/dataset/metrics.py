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
