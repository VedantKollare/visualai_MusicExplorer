"""Representation changes retain compatible queries and validate before committing."""
from pathlib import Path
import pytest
from music_genome.explorer import initial_state
from music_genome.representation_state import switch_representation


class Reference:
    def __init__(self):
        self.calls=[]
        self.tracks=[]

    def feature_store(self,model):
        self.calls.append(('features',model))

    def retrieve(self,model,query):
        self.calls.append(('query',model,query.copy()))


def test_switch_retains_query_grid_and_synchronizes_native_widgets():
    source={**initial_state(),'model':'mel_pca','query':{'kind':'example','value':'track'},
            'layout':'Hilbert','columns':8,'page_size':32,'k':32,'selected_id':'result'}
    session={'spectro_view':source}
    reference=Reference()
    switch_representation(session,reference,'spectro_view','Foundation models','MERT')
    target=session['view']
    assert target['query']==source['query'] and target['selected_id']=='result'
    assert target['layout']==session['ui_layout']=='Hilbert'
    assert target['columns']==session['ui_columns']==8
    assert target['page_size']==target['k']==session['ui_shown']==32
    assert target['model']==session['ui_model']=='MERT'
    assert session['representation_tab']=='Foundation models'
    assert session['search_mode']=='Library song' and session['library_song']=='track'
    assert reference.calls[-1]==('query','MERT',source['query'])
    switch_representation(session,reference,'view','Spectrogram','cqt_pixels')
    assert session['sp_transform']=='cqt' and session['sp_descriptor']=='pixels'
    assert session['spectro_view']['query']==source['query']


def test_text_cannot_silently_change_into_an_audio_only_query():
    state={**initial_state(),'query':{'kind':'text','value':'piano music'}}
    session={'view':state.copy(),'representation_tab':'Foundation models'}
    reference=Reference()
    with pytest.raises(ValueError,match='Text queries use CLAP'):
        switch_representation(session,reference,'view','Spectrogram')
    assert session=={'view':state,'representation_tab':'Foundation models'}
    assert not reference.calls
    with pytest.raises(ValueError,match='available feature space'):
        switch_representation(session,reference,'view','Foundation models','unknown')


def test_transferred_upload_survives_source_cleanup(tmp_path):
    path=tmp_path/'upload.wav';path.write_bytes(b'query audio')
    session={'spectro_view':{**initial_state(),'model':'stft_pca','query':{'kind':'audio','value':str(path)}}}
    switch_representation(session,Reference(),'spectro_view','Foundation models')
    copied=Path(session['view']['query']['value'])
    path.unlink()
    assert copied.is_file() and copied.read_bytes()==b'query audio'
    session['_representation_uploads'].cleanup()


def test_handcrafted_switch_uses_existing_weighted_search(monkeypatch):
    class Store:
        def __init__(self,tracks):
            self.queries=[]
        def cached_search(self,query,weights):
            self.queries.append((query,weights))
    monkeypatch.setattr('music_genome.handcrafted.HandcraftedStore',Store)
    query={'kind':'example','value':'track'}
    session={'view':{**initial_state(),'query':query},'hc_view':{'weights':{'rhythm':2,'timbre':1}}}
    switch_representation(session,Reference(),'view','Handcrafted')
    assert session['hc_store'].queries==[(query,{'rhythm':2,'timbre':1})]
    assert session['hc_view']['query']==query and session['hc_song']=='track'
