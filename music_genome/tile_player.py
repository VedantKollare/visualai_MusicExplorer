"""Streamlit adapter for one Pillow canvas and one browser audio player."""
import base64
import mimetypes
import uuid
from pathlib import Path

import streamlit as st
from streamlit import runtime

from .exports import grid_png
from .canvas_controls import control_spec, apply_control, similarity_description
from .representation_state import representation_spec, switch_representation
from .grid import GAP, PITCH, TILE, relayout_grid
from .playback import preview_wav

ASSETS = Path(__file__).with_name("tile_player_assets")


@st.cache_resource
def component():
    """Register the small component once, shared by both grid layouts."""
    return st.components.v2.component(
        "music_genome.tile_player",
        html='<div class="grid-shell"><div class="grid-toolbar"></div><aside class="grid-side"></aside><div class="grid-canvases"></div></div><p class="playback-error" role="status"></p>',
        css=(ASSETS / "player.css").read_text(encoding="utf-8") + (ASSETS.parent / "ui/spectral_lens_assets/lens.css").read_text(),
        js=(ASSETS.parent / "ui/spectral_lens_assets/lens_core.js").read_text()+"\n".join((ASSETS / name).read_text(encoding="utf-8")
                     for name in ("playback.js", "query_timeline.js", "fingerprint.js", "controls.js", "viewport.js", "player.js")),
    )


@st.cache_resource
def query_component():
    """Use the same audio controller for the query reference and result tiles."""
    return st.components.v2.component(
        "music_genome.query_preview",
        html='<div class="music-grid"></div><p class="playback-error" role="status"></p>',
        css=(ASSETS / "player.css").read_text(encoding="utf-8"),
        js="\n".join((ASSETS/name).read_text(encoding="utf-8")
                     for name in ("playback.js", "query_timeline.js", "query.js")),
    )


def render_playback_guard():
    """Reset the shared player even when a newly opened tab has no audio controls."""
    return query_component()(key="music_playback_guard", height="content", data={
        "preview": None, "context": "guard",
        "epoch": st.session_state.setdefault("_playback_epoch", uuid.uuid4().hex)})


def query_preview_data(explorer, state, key):
    """Keep one private excerpt per session and leave the active query unchanged."""
    preview = explorer.query_preview(state["query"])
    data = {"preview": None}
    if preview:
        identity = (preview.track_id, Path(preview.audio_path).stat().st_mtime_ns, preview.duration)
        if st.session_state.get("_query_preview_identity") != identity:
            st.session_state._query_preview_wav = preview_wav(preview)
            st.session_state._query_preview_identity = identity
        url = runtime.get_instance().media_file_mgr.add(st.session_state._query_preview_wav, "audio/wav", key)
        data["preview"] = {"track_id": preview.track_id, "title": preview.title, "artist": preview.artist,
                           "duration": preview.duration, "source": preview.source, "audio_url": url}
    else:
        st.session_state.pop("_query_preview_identity", None)
        st.session_state.pop("_query_preview_wav", None)
    return data['preview']


def render_query_preview(explorer, state, key="music_query_preview", compact=False):
    """Use the same prepared reference in the page and full-screen controls."""
    data = {'preview':query_preview_data(explorer,state,key), 'compact':compact,
            'epoch':st.session_state.setdefault('_playback_epoch',uuid.uuid4().hex)}
    return query_component()(key=key, data=data, height='content')


def audio_url(track):
    """Let Streamlit serve only visible excerpts; browsers fetch on play."""
    from .settings import AUDIO_ENABLED
    if not AUDIO_ENABLED or not Path(track.audio_path).is_file():
        return None
    # Keep the runtime-specific media adapter in this single function.
    return runtime.get_instance().media_file_mgr.add(
        track.audio_path, mimetypes.guess_type(track.audio_path)[0] or "application/octet-stream",
        f"music_genome.audio.{track.track_id}")


def canvas_data(grid, lookup, selected_id, resolve_audio=audio_url):
    """Use the renderer's cell map for every interactive tile boundary."""
    tiles = []
    for (row, col), track_id in grid.cells.items():
        track = lookup[track_id]
        tiles.append({"track_id": track_id, "title": track.label, "artist": track.artist,
                      "audio_url": resolve_audio(track), "duration": track.excerpt_duration_s,
                      "left": (GAP + col * PITCH) * grid.render_scale / grid.image.width * 100,
                      "top": (GAP + row * PITCH) * grid.render_scale / grid.image.height * 100,
                      "width": TILE * grid.render_scale / grid.image.width * 100, "height": TILE * grid.render_scale / grid.image.height * 100})
    return {"image": "data:image/png;base64," + base64.b64encode(grid_png(grid)).decode(),
            "width": grid.image.width, "height": grid.image.height,
            "tiles": tiles, "selected_id": selected_id}


def render_canvas(grid, explorer, state, key, on_select=None, hover_overlay=False,
                  control_prefix=None, state_key=None, on_query=None, fullscreen_slot="primary", matches=None):
    """Selection updates Python; play, pause and stop stay inside the tile."""
    def select():
        track_id = st.session_state.get(key, {}).get("selected")
        if track_id in grid.cells.values() and track_id in explorer.lookup:
            if on_select:
                on_select(track_id)
            else:
                st.session_state.view["selected_id"] = track_id

    def change_controls():
        patch = st.session_state.get(key, {}).get('controls')
        if not isinstance(patch,dict) or not state_key:
            return
        try:
            if 'representation' in patch or 'model' in patch:
                family=patch.get('representation',representation_spec(state_key,state)['family'])
                switch_representation(st.session_state,explorer,state_key,family,patch.get('model'))
            elif isinstance(patch.get('query_id'),str) and patch['query_id'] in explorer.lookup and on_query:
                on_query(patch['query_id'])
            else:
                apply_control(st.session_state,state_key,control_prefix,patch,grid.pages)
            st.session_state.pop(key+'_control_error',None)
        except (ValueError,OSError,RuntimeError) as exc:
            st.session_state[key+'_control_error'] = str(exc)

    data = canvas_data(grid, explorer.lookup, state["selected_id"])
    data['label'] = state.get('compare_layout','Hilbert') if fullscreen_slot=='comparison' else state['layout']
    if state.get('compare'):
        # Both panels use the same clean tile images, scores and page of songs.
        other_layout = state['layout'] if fullscreen_slot=='comparison' else state.get('compare_layout','Hilbert')
        comparison = relayout_grid(grid, int(state['columns']), other_layout, state.get('show_path',False))
        data['comparison'] = {**canvas_data(comparison, explorer.lookup, state['selected_id']), 'label':other_layout}
    # Reuse the retrieval scores; layout and playback never recompute similarity.
    scores=dict(matches or [])
    score_name='Distance' if 'weights' in state else 'Cosine'
    for tile in data['tiles'] + data.get('comparison',{}).get('tiles',[]):
        if tile['track_id'] in scores:
            tile['score']=float(scores[tile['track_id']])
            tile['score_name']=score_name
    data["hover_overlay"] = hover_overlay
    data["fullscreen_slot"] = fullscreen_slot
    data["epoch"] = st.session_state.setdefault("_playback_epoch", uuid.uuid4().hex)
    if control_prefix and state_key:
        data['controls'] = control_spec(explorer,state,grid)
        data['controls']['representation'] = representation_spec(state_key,state)
        data['controls']['similarity'] = similarity_description(state)
        data['controls']['can_query'] = on_query is not None
        data['controls']['error'] = st.session_state.get(key+'_control_error','')
        data['controls']['preview'] = query_preview_data(explorer,state,key+'_reference')
        try:
            if state.get('query') and state['query']['kind']!='text':
                if state_key=='spectro_view':
                    from .ui.query_spectrum import query_spectrum
                    data['controls']['spectrum']=query_spectrum(explorer,state['query'],state['model'])
                elif state_key=='hc_view':
                    from .ui.handcrafted_visuals import fingerprint_rows
                    import numpy as np
                    values,raw,_=st.session_state.hc_store.query_vector(state['query']['kind'],state['query']['value'])
                    data['controls']['fingerprint']=fingerprint_rows(values,raw,~np.isfinite(raw)).to_dict('records')
        except (ValueError,OSError,RuntimeError) as exc:
            data['controls']['spectrum_error'] = str(exc)
    return component()(key=key, data=data, on_selected_change=select,
                       on_controls_change=change_controls, height="content")
