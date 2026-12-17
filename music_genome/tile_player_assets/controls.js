// Shared full-screen controls send edits to the owning Python view.
function gridControls(shell, data, send, controller) {
  const side=shell.querySelector('.grid-side');side.replaceChildren();
  side.setAttribute('aria-label','Full screen controls');side.removeAttribute('aria-busy');
  const spec=data.controls;
  const element=(tag,text='',className='')=>{const node=document.createElement(tag);node.textContent=text;node.className=className;return node;};
  const button=(text,action)=>{const node=element('button',text);node.type='button';node.onclick=action;return node;};
  const section=title=>{const node=element('section');node.append(element('h3',title));side.append(node);return node;};
  const change=patch=>{
    side.setAttribute('aria-busy','true');
    side.querySelectorAll('input,select,button').forEach(node=>node.disabled=true);
    send('controls',patch);
  };
  const field=(parent,label,input)=>{const wrapper=element('label','','grid-field');wrapper.append(element('span',label),input);parent.append(wrapper);return input;};
  const select=(parent,label,options,value,action)=>{
    const input=element('select');
    const entries=Array.isArray(options)?options.map(value=>[value,String(value)]):Object.entries(options);
    entries.forEach(([value,label])=>{const option=element('option',label);option.value=value;input.append(option);});
    input.value=value;input.onchange=()=>action(input.value);return field(parent,label,input);
  };
  let update=()=>{},cleanupSpectrum=()=>{},cleanupTimeline=()=>{};
  if(spec) {
    if(spec.representation) {
      const rep=spec.representation,panel=section('Representation');
      select(panel,'Representation',rep.families,rep.family,value=>change({representation:value}));
      if(rep.transforms) {
        select(panel,'Transform',rep.transforms,rep.transform,value=>change({model:`${value}_${rep.descriptor}`}));
        select(panel,'Descriptor',rep.descriptors,rep.descriptor,value=>change({model:`${rep.transform}_${value}`}));
      }
      if(rep.models) select(panel,'Embedding model',rep.models,rep.model,value=>change({model:value}));
    }
    const query=section('Query');query.append(element('p',spec.query_title,'grid-query-title'));
    if(spec.similarity){const method=element('p',spec.similarity.label,'grid-spectrum-note');method.title=spec.similarity.help;query.append(method);}
    if(spec.preview) {
      const preview=spec.preview;
      const play=button('Play query',()=>controller.toggle(preview,'query'));
      play.className='grid-query-play';
      const timeline=queryTimeline(controller,preview);cleanupTimeline=timeline.destroy;
      query.append(play,timeline.element);
      update=()=>{play.textContent=controller.track?.track_id===preview.track_id && !controller.audio.paused?'Pause query':'Play query';};
      controller.listeners.add(update);update();
    }
    if(spec.spectrum) {
      const preview=element('div','','grid-query-lens');
      const lens=element('div','','spectral-lens');
      const enlarge=button('Enlarge spectrogram',()=>{
        const expanded=preview.classList.toggle('is-enlarged');
        enlarge.textContent=expanded?'Close enlarged preview':'Enlarge spectrogram';
        enlarge.setAttribute('aria-expanded',String(expanded));
      });
      enlarge.setAttribute('aria-expanded','false');
      preview.append(element('p','Query spectrogram','grid-spectrum-label'),lens,enlarge);query.append(preview);
      cleanupSpectrum=spectralLens(lens,spec.spectrum);

    }
    if(spec.fingerprint) {
      const preview=element('div','','grid-query-lens'),fingerprint=element('div');
      const enlarge=button('Enlarge fingerprint',()=>{
        const expanded=preview.classList.toggle('is-enlarged');
        enlarge.textContent=expanded?'Close enlarged preview':'Enlarge fingerprint';
        enlarge.setAttribute('aria-expanded',String(expanded));
      });
      enlarge.setAttribute('aria-expanded','false');
      preview.append(element('p','Query fingerprint','grid-spectrum-label'),fingerprint,enlarge);query.append(preview);
      gridFingerprint(fingerprint,spec.fingerprint);
    }
    if(spec.spectrum_error) query.append(element('p',spec.spectrum_error,'grid-spectrum-note'));
    if(spec.can_query) {
      // Search titles, artists and IDs locally; only the chosen ID is sent back.
      const search=element('input');search.type='search';search.placeholder='Title, artist or track ID';
      const chosen=side.songChoice ||= {text:'',id:null};search.value=chosen.text;
      field(query,'Find a library song',search);
      const matches=element('div','','grid-song-matches');query.append(matches);
      const find=button('Find similar',()=>change({query_id:chosen.id}));find.disabled=!chosen.id;
      const choose=song=>{chosen.id=song[0];chosen.text=`${song[1]} — ${song[2]}`;search.value=chosen.text;matches.replaceChildren();find.disabled=false;};
      search.oninput=()=>{
        chosen.id=null;chosen.text=search.value;find.disabled=true;matches.replaceChildren();
        const text=search.value.trim().toLowerCase();if(!text) return;
        const songs=spec.songs.filter(song=>song.join(' ').toLowerCase().includes(text)).slice(0,6);
        for(const song of songs) {
          const item=button(song[1],()=>choose(song));item.append(element('small',song[2]));matches.append(item);
        }
        if(!songs.length) matches.append(element('small','No matching songs.'));
      };
      const actions=element('div','','grid-control-pair');
      actions.append(button('Random',()=>choose(spec.songs[Math.floor(Math.random()*spec.songs.length)])),find);query.append(actions);
    }
    if(spec.has_query) query.append(button('Clear query',()=>change({action:'clear_query'})));
    if(spec.error){const error=element('p',spec.error,'grid-control-error');error.setAttribute('role','alert');query.append(error);}

    const layout=section('Grid layout');
    select(layout,'Grid view',{'single':'Single grid','compare':'Side by side'},spec.compare?'compare':'single',value=>{
      // Returning to one panel keeps the primary full-screen owner alive.
      if(value==='single' && window.__soundAtlasFullscreen) window.__soundAtlasFullscreen.slot='primary';
      change({compare:value==='compare'});
    });
    select(layout,'Track ordering',spec.orders,spec.order,value=>change({order:value}));
    select(layout,'Grid traversal',spec.layouts,spec.layout,value=>change({layout:value}));
    if(spec.compare) select(layout,'Second traversal',spec.layouts,spec.compare_layout,value=>change({compare_layout:value}));
    const columns=element('input');columns.type='range';columns.min=2;columns.max=8;columns.step=1;columns.value=spec.columns;
    const label=field(layout,`Columns · ${spec.columns}`,columns).parentElement.firstChild;
    columns.oninput=()=>label.textContent=`Columns · ${columns.value}`;
    columns.onchange=()=>change({columns:Number(columns.value)});
    select(layout,'Songs shown',[8,16,32,64],spec.count,value=>change({count:Number(value)}));
    const path=element('input');path.type='checkbox';path.checked=spec.show_path;path.onchange=()=>change({show_path:path.checked});
    const pathLabel=element('label','','grid-check');pathLabel.append(path,element('span','Numbered scan path'));layout.append(pathLabel);
    layout.append(button('Shuffle again',()=>change({action:'shuffle'})));

    const filter=section('Collection');
    const input=element('input');input.type='search';input.value=spec.filter;input.placeholder='Artist, title or tags';
    field(filter,'Filter metadata',input);
    const apply=()=>change({filter:input.value});input.onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();apply();}};
    filter.append(button('Apply filter',apply));
    const pages=element('div','','grid-control-pair');
    const previous=button('← Previous',()=>change({page:spec.page-1}));previous.disabled=spec.page<=1;
    const next=button('Next →',()=>change({page:spec.page+1}));next.disabled=spec.page>=spec.pages;
    pages.append(previous,next);filter.append(pages,element('p',`${spec.total.toLocaleString()} songs · ${spec.page} / ${Math.max(1,spec.pages)}`,'grid-page-count'));
  }
  const zoom=section('Zoom');zoom.append(element('div','','grid-zoom-slot'));
  side.prepend(zoom);
  zoom.append(element('p','Scroll to zoom. Drag or use arrow keys to pan. Press 0 to fit.','grid-control-hint'));
  return ()=>{controller.listeners.delete(update);cleanupSpectrum();cleanupTimeline();};
}
