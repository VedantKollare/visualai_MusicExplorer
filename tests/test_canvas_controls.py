"""Full-screen edits must update the existing view, rather than a separate copy."""
import pytest
from music_genome.canvas_controls import apply_control


@pytest.mark.parametrize('key,prefix',[('view','ui_'),('hc_view','hc_'),('spectro_view','sp_')])
def test_fullscreen_controls_sync_widgets_without_losing_query(key,prefix):
    query={'kind':'example','value':'song_1'}
    session={key:{'query':query,'page':3,'seed':42,'selected_id':'song_2','order':'Similarity'}}
    apply_control(session,key,prefix,{'layout':'Hilbert','count':32,'columns':8,
                                    'compare':True,'compare_layout':'Zigzag'},10)
    assert session[key]['query']==query and session[key]['selected_id']=='song_2'
    assert session[key]['page_size']==session[key]['k']==session[prefix+'shown']==32
    assert session[key]['columns']==session[prefix+'columns']==8
    assert session[key]['layout']==session[prefix+'layout']=='Hilbert'
    assert session[key]['compare'] is session[prefix+'compare'] is True
    assert session[key]['compare_layout']==session[prefix+'compare_layout']=='Zigzag'
    assert session[key]['page']==1
    apply_control(session,key,prefix,{'page':99},10)
    assert session[key]['page']==10
    apply_control(session,key,prefix,{'action':'shuffle'},10)
    assert session[key]['seed']==session[prefix+'seed']==43
    assert session[key]['order']==session[prefix+'order']=='Random'


def test_invalid_settings_and_unavailable_similarity_do_not_change_view():
    state={'query':None,'columns':4,'order':'Original','page':2}
    session={'view':state}
    apply_control(session,'view','ui_',{'order':'Similarity','columns':99,'filter':[],'show_path':'yes'},4)
    assert state=={'query':None,'columns':4,'order':'Original','page':2}
    apply_control(session,'view','ui_',{'action':'clear_query'},4)
    assert state['query'] is None and session['ui_order']=='Original' and state['page']==1
