"""Switch representation while retaining compatible queries and shared grid settings."""
import shutil
import tempfile
from pathlib import Path

from .explorer import initial_state
from .settings import MODELS, AUDIO_ENABLED
from .spectro import store, transforms, descriptors

FAMILIES = {'Spectrogram':('spectro_view','sp_'), 'Handcrafted':('hc_view','hc_'),
            'Foundation models':('view','ui_')}
SHARED = ('query','selected_id','order','layout','columns','page_size','k','seed',
          'metadata_filter','tag_group','tag','show_path','compare','compare_layout')


def family_for(state_key):
    return next(name for name,(key,_) in FAMILIES.items() if key==state_key)


def representation_spec(state_key, state):
    family = family_for(state_key)
    spec = {'family':family,'families':list(FAMILIES)}
    if family=='Spectrogram':
        transform,descriptor = store.split(state['model'])
        spec.update(transform=transform,descriptor=descriptor,
                    transforms=transforms.LABELS,descriptors=descriptors.LABELS)
    elif family=='Foundation models':
        spec.update(model=state['model'],models=list(MODELS))
    return spec


def switch_representation(session, explorer, state_key, family, model=None):
    """Validate first, then update the target view and its existing widgets together."""
    if family not in FAMILIES:
        raise ValueError('Choose an available representation.')
    key,prefix = FAMILIES[family]
    source = session[state_key]
    defaults = initial_state()
    if family=='Spectrogram':
        defaults['model']='stft_pca'
    if family=='Handcrafted':
        from .handcrafted import GROUPS
        defaults.update(weights={g:1. for g in GROUPS},attribute_ranges={})
    target = {**defaults,**session.get(key,{})}
    target.update({field:source[field] for field in SHARED if field in source},page=1)
    if model is not None:
        target['model']=model
    choices = store.REPRESENTATIONS if family=='Spectrogram' else MODELS
    if family!='Handcrafted' and target['model'] not in choices:
        raise ValueError('Choose an available feature space.')
    query = target['query']
    if query and query['kind']=='text' and (family!='Foundation models' or target['model']!='CLAP'):
        raise ValueError('Text queries use CLAP. Choose a library song before switching to this representation.')

    # Reuse the same frozen encoders and weighted handcrafted search as regular queries.
    if family=='Handcrafted':
        from .handcrafted import HandcraftedStore
        if session.get('hc_store_for') is not explorer:
            session['hc_store']=HandcraftedStore(explorer.tracks)
            session['hc_store_for']=explorer
        if query:
            session['hc_store'].cached_search(query,target['weights'])
    else:
        explorer.feature_store(target['model'])
        if query:
            explorer.retrieve(target['model'],query)

    # Keep transferred uploads independent of another view's cleanup.
    if query and query['kind']=='audio':
        if '_representation_uploads' not in session:
            session['_representation_uploads']=tempfile.TemporaryDirectory(prefix='sound-atlas-query-')
        folder=session['_representation_uploads']
        path = Path(query['value'])
        if path.parent!=Path(folder.name):
            with tempfile.NamedTemporaryFile(dir=folder.name,suffix=path.suffix,delete=False) as copy:
                destination=Path(copy.name)
            shutil.copyfile(path,destination)
            target['query']={**query,'value':str(destination)}
    session[key]=target
    session['representation_tab']=family
    fields={'order':'order','layout':'layout','columns':'columns','shown':'page_size',
            'filter':'metadata_filter','seed':'seed','path':'show_path','tag_group':'tag_group',
            'compare':'compare','compare_layout':'compare_layout'}
    for widget,field in fields.items():
        session[prefix+widget]=target[field]
    session[prefix+'tag_'+target['tag_group']]=target['tag']
    if family=='Spectrogram':
        session['sp_transform'],session['sp_descriptor']=store.split(target['model'])
    elif family=='Foundation models':
        session['ui_model']=target['model']
    if query:
        mode = {'example':'Library song','audio':'Audio file','text':'Description' if AUDIO_ENABLED else 'Saved description'}[query['kind']]
        session[{'Spectrogram':'sp_mode','Handcrafted':'hc_mode','Foundation models':'search_mode'}[family]]=mode
        if query['kind']=='example':
            session[{'Spectrogram':'sp_library_song','Handcrafted':'hc_song','Foundation models':'library_song'}[family]]=query['value']
