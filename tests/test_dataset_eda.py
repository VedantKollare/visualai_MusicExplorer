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
