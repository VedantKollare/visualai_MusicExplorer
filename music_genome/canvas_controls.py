"""Shared control values and state updates for the normal and full-screen grids."""
from .settings import LAYOUTS, ORDERS


def control_spec(explorer, state, grid):
    """Describe controls without changing retrieval or cell ordering."""
    query = state.get('query')
    title = 'Browsing the library'
    if query:
        title = explorer.lookup[query['value']].label if query['kind'] == 'example' else ('Uploaded audio' if query['kind'] == 'audio' else query['value'])
    return {'order':state['order'], 'orders':[o for o in ORDERS if query or o != 'Similarity'],
            'layout':state['layout'], 'layouts':list(LAYOUTS), 'columns':state['columns'],
            'compare':state.get('compare',False), 'compare_layout':state.get('compare_layout','Hilbert'),
            'count':state['page_size'], 'filter':state['metadata_filter'],
            'show_path':state.get('show_path',False), 'page':grid.page, 'pages':grid.pages,
            'total':grid.total, 'query_title':title, 'has_query':bool(query),
            'songs':[[t.track_id,t.label,t.artist or 'Artist unavailable'] for t in explorer.tracks]}


def apply_control(session, state_key, prefix, patch, pages):
    """Update the owning view and its existing widgets together, before the rerun."""
    state = session[state_key]
    # Only declared, valid settings can change the shared view.
    fields = {'order':('order','order'), 'layout':('layout','layout'),
              'columns':('columns','columns'), 'count':('page_size','shown'),
              'filter':('metadata_filter','filter'), 'show_path':('show_path','path'),
              'compare':('compare','compare'), 'compare_layout':('compare_layout','compare_layout')}
    valid = {'order': [o for o in ORDERS if state.get('query') or o != 'Similarity'],
             'layout':LAYOUTS, 'compare_layout':LAYOUTS, 'columns':range(2,9), 'count':[8,16,32,64]}
    for name, (field, widget) in fields.items():
        if name not in patch:
            continue
        value = patch[name]
        if name in valid and value not in valid[name]:
            continue
        if name == 'filter' and (not isinstance(value,str) or len(value)>500):
            continue
        if name in ('show_path','compare') and not isinstance(value,bool):
            continue
        state[field] = value
        session[prefix+widget] = value
        if name == 'count':
            state['k'] = value
        state['page'] = 1
    if patch.get('action') == 'shuffle':
        state.update(seed=state['seed']+1,order='Random',page=1)
        session[prefix+'seed'],session[prefix+'order'] = state['seed'],'Random'
    if patch.get('action') == 'clear_query':
        state.update(query=None,order='Original',page=1)
        session[prefix+'order'] = 'Original'
    if isinstance(patch.get('page'),int):
        state['page'] = max(1,min(max(1,pages),patch['page']))


def similarity_description(state):
    """Describe the displayed score separately from any ranking correction."""
    if 'weights' in state:
        return {'label':'Handcrafted · weighted distance · lower is closer',
                'help':'The normalized weights combine six group RMS distances on frozen standardized features. Each group is calibrated by typical reference-pair distance.'}
    model=state['model']
    from .spectro import store
    if model in store.REPRESENTATIONS:
        return {'label':store.label(model)+' · cosine similarity · higher is closer',
                'help':'Scores are raw cosine between L2-normalized descriptor vectors. Ranking applies CSLS reference-neighbour correction, so the score order can differ from raw cosine order.'}
    return {'label':model+' · cosine similarity · higher is closer',
            'help':'Cosine is the dot product of L2-normalized embedding vectors. CLAP compares audio with audio or text; MERT compares audio vectors. Values are not probabilities.'}
