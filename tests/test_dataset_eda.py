"""Check metadata completeness and explicit exclusion counts without audio processing."""
from dataclasses import replace
import pytest

from music_genome.analysis.dataset.metrics import recordings, completeness, exclusion_reason, inventory


def test_unknown_metadata_stays_missing(tracks):
    partial = replace(tracks[0], title='', artist='', album='', genre_tags=None,
                      instrument_tags=None, mood_tags=None)
    frame = recordings([partial, tracks[1]])
    assert frame.iloc[0]['Genre']=='Unknown'
    values = completeness(frame).set_index('Field')
    assert values.loc['Title','Present']==.5
    assert values.loc['Artist','Missing']==1
    assert values.loc['Genre','Present']==.5
    assert values.loc['Instrument tags','Present']==0
    assert values.loc['Mood tags','Present']==0
    assert frame['Duration (s)'].tolist()==[partial.excerpt_duration_s,tracks[1].excerpt_duration_s]


@pytest.mark.parametrize('status,error,expected',[
    ('valid','','Usable'),
    ('excluded','Track licence is missing.','Missing licence'),
    ('excluded','Cannot decode audio.','Decode failure'),
    ('excluded','Audio excerpt is silent.','Silent excerpt'),
    ('excluded','Unexpected source condition.','Other exclusion')])
def test_preparation_reason_uses_recorded_failure(status,error,expected):
    assert exclusion_reason({'status':status,'error':error})==expected


def test_optional_inventory(tmp_path):
    assert inventory(tmp_path/'absent.csv').empty


def test_song_balance_does_not_hide_artist_dominance(tracks):
    from music_genome.analysis.dataset.metrics import genre_summary
    rows = [replace(tracks[0], artist='A', album='Same', genre_tags=('Rock',)),
            replace(tracks[1], artist='A', album='Same', genre_tags=('Rock',)),
            replace(tracks[2], artist='A', album='Same', genre_tags=('Folk',)),
            replace(tracks[3], artist='B', album='Same', genre_tags=('Folk',))]
    summary = genre_summary(recordings(rows)).set_index('Genre')
    assert summary.loc['Rock', 'Songs'] == summary.loc['Folk', 'Songs'] == 2
    assert summary.loc['Rock', 'Artist names'] == 1
    assert summary.loc['Folk', 'Artist names'] == 2
    assert summary.loc['Rock', 'Largest artist share'] == 1
    assert summary.loc['Folk', 'Largest artist share'] == .5
    assert summary.loc['Folk', 'Artist–album groups'] == 2


def test_artist_overlap_counts_sets_and_excludes_unknown_names(tracks):
    from music_genome.analysis.dataset.metrics import artist_overlap
    rows = [replace(tracks[0], artist='A', genre_tags=('Rock',)),
            replace(tracks[1], artist='A', genre_tags=('Rock',)),
            replace(tracks[2], artist='A', genre_tags=('Folk',)),
            replace(tracks[3], artist='B', genre_tags=('Folk',)),
            replace(tracks[4], artist='', genre_tags=('Rock',))]
    cells = artist_overlap(recordings(rows)).set_index(['Row', 'Column'])
    assert cells.loc[('Rock', 'Folk'), 'Value'] == .5
    assert cells.loc[('Rock', 'Folk'), 'Shared artist names'] == 1
    assert cells.loc[('Folk', 'Rock'), 'Artist names in union'] == 2


def test_secondary_tags_use_all_genre_songs_as_denominator(tracks):
    from music_genome.analysis.dataset.metrics import secondary_tags
    rows = [replace(tracks[0], genre_tags=('Rock', 'Punk', 'Punk')),
            replace(tracks[1], genre_tags=('Rock',)),
            replace(tracks[2], genre_tags=('Folk', 'Punk'))]
    result = secondary_tags(rows).set_index(['Row', 'Column'])
    assert result.loc[('Rock', 'Punk'), 'Value'] == .5
    assert result.loc[('Rock', 'Punk'), 'Tagged songs'] == 1
    assert result.loc[('Folk', 'Punk'), 'Value'] == 1


def test_concentration_and_artist_sizes_count_groups_not_recordings():
    import pandas as pd
    from music_genome.analysis.dataset.metrics import concentration, artist_size_distribution
    counts = pd.DataFrame({'Songs': [1, 3]})
    curve = concentration(counts, 'Artists')
    assert curve['Group share'].tolist() == [0, .5, 1]
    assert curve['Song share'].tolist() == [0, .75, 1]
    buckets = artist_size_distribution(counts).set_index('Songs per artist')
    assert buckets.loc['1', 'Artist names'] == 1
    assert buckets.loc['2–4', 'Artist names'] == 1
    assert buckets['Artist names'].sum() == 2


def test_acoustic_summaries_use_finite_raw_values_and_pair_counts():
    import pandas as pd
    from music_genome.analysis.dataset.metrics import quantiles_by_genre, feature_correlations
    frame = pd.DataFrame({'Genre': ['Rock'] * 4, 'Tempo': [100., 120., 140., float('inf')],
                          'Onsets': [1., 2., 3., float('nan')]})
    summary = quantiles_by_genre(frame, ['Tempo', 'Onsets']).set_index('Feature')
    assert summary.loc['Tempo', 'Songs'] == 3
    assert summary.loc['Tempo', 'Median'] == 120
    assert summary.loc['Tempo', 'P10'] == 104
    result = feature_correlations(frame, ['Tempo', 'Onsets']).set_index(['Row', 'Column'])
    assert result.loc[('Tempo', 'Onsets'), 'Value'] == pytest.approx(1)
    assert result.loc[('Tempo', 'Onsets'), 'Paired songs'] == 3
