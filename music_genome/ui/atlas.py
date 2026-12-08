"""Apple Embedding Atlas over cached CLAP projections, with lazy point media."""
import pandas as pd
import streamlit as st

from ..atlas_media import start_media_server
from ..features import load_features
from ..projections import compute_projection, load_projection, projection_path, projection_spec


@st.cache_resource
def clap_source(tracks):
    matrix, config = load_features("CLAP", tracks)
    matrix.flags.writeable = False
    return matrix, config


@st.cache_resource
def media_server(tracks):
    return start_media_server(tracks)


def atlas_frame(tracks, xy, base_url):
    """URLs load only when Atlas renders a point's thumbnail or audio control."""
    if xy.shape != (len(tracks), 2):
        raise ValueError("Atlas coordinates must match the catalog IDs.")
    rows = []
    for index, (track, point) in enumerate(zip(tracks, xy)):
        genre = ", ".join(track.genre_tags or ())
        rows.append({"__row_index__": index, "track_id": track.track_id, "title": track.label,
                     "artist": track.artist, "genre": genre,
                     "description": f"{track.label} · {track.artist} · {genre} · {track.track_id}",
                     "thumbnail": f"{base_url}/thumbnail/{track.track_id}",
                     "audio": f"{base_url}/audio/{track.track_id}", "x": float(point[0]), "y": float(point[1])})
    return pd.DataFrame(rows)


def render(explorer):
    from embedding_atlas.streamlit import embedding_atlas

    st.subheader("CLAP Embedding Atlas")
    st.caption("Click a dot to pin its metadata thumbnail and audio controls. Pan and zoom to explore the map.")
    # Keep projection choices above the interactive map.
    method = st.radio("Projection", ["UMAP", "t-SNE"], horizontal=True, key="atlas_method")
    with st.expander("Projection settings"):
        with st.form("atlas_settings"):
            seed = st.number_input("Projection seed", value=42, min_value=0, step=1)
            neighbors, min_dist, perplexity = 15, .1, 30
            if method == "UMAP":
                neighbors = st.slider("Neighbors", 5, 50, 15)
                min_dist = st.slider("Minimum distance", 0., 1., .1, step=.05)
            else:
                perplexity = st.slider("Perplexity", 5, 80, 30)
            recompute = st.form_submit_button("Apply projection settings")
    # Reuse validated CLAP vectors and matching coordinate caches.
    tracks = tuple(explorer.tracks)
    try:
        matrix, config = clap_source(tracks)
        spec = projection_spec(tracks, matrix, config, method, seed, neighbors, min_dist, perplexity)
        path = projection_path(spec)
        if not path.exists() and not recompute:
            if not st.button(f"Compute {method} projection", key="compute_atlas"):
                st.info("This layout has not been prepared yet. Compute it once to start exploring.")
                return
        if not path.exists():
            with st.spinner(f"Computing {method} from {len(tracks):,} CLAP vectors…"):
                xy = compute_projection(tracks, matrix, spec)
        else:
            xy = load_projection(path, tracks, spec)
        server = media_server(tracks)
    except (ValueError, OSError) as exc:
        st.error(str(exc))
        return
    # Native detail renderers fetch only the selected recording.
    frame = atlas_frame(tracks, xy, f"http://127.0.0.1:{server.server_port}")
    styles = {"thumbnail": {"renderer": "image", "display": "full", "options": {"size": 176}},
              "audio": {"renderer": "audio", "display": "full"},
              "title": {"display": "hidden"}, "artist": {"display": "hidden"},
              "description": {"display": "hidden"}, "x": {"display": "hidden"}, "y": {"display": "hidden"},
              "__row_index__": {"display": "hidden"}}
    st.caption(f"{len(frame):,} songs · CLAP · {method} · cosine input metric · seed {seed}. "
               "Map distances are an approximation; retrieval uses the original embeddings.")
    # Empty labels work with the pinned component version.
    embedding_atlas(frame, x="x", y="y", text="description", labels=[],
                    show_table=False, show_charts=False, point_size=3,
                    initial_state={"columnStyles": styles}, key=f"atlas_{path.stem}")
