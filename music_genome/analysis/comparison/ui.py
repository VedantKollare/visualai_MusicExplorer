"""Compare representation geometry against source genre labels."""
from music_genome.ui.help import section, metric_help, METRICS
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from music_genome import handcrafted as hc
from music_genome import handcrafted_eda as eda
FAMILY_COLOURS = {'AI model (Tejas)': '#b6a7cb', 'Handcrafted (Aryan)': '#91b8c8', 'Spectrogram (Vedant)': '#ddc49a'}
GREY = "#8a94a6"

def _spaces(explorer, store):
    """Every representation whose cache exists: name -> (family, track IDs, distance function input)."""
    from music_genome.spectro import store as spectro
    found, missing = {}, []
    for name in ("CLAP", "MERT", *spectro.REPRESENTATIONS):
        try:
            matrix, config = explorer.feature_store(name)
        except (ValueError, OSError):
            missing.append(name)
            continue
        family = "Spectrogram (Vedant)" if name in spectro.REPRESENTATIONS else "AI model (Tejas)"
        label = spectro.label(name) if name in spectro.REPRESENTATIONS else name
        found[label] = (family, list(config.get("track_ids", explorer.ids)), matrix)
    return found, missing


def render_comparison(explorer, store):
    st.subheader("Which representation groups genres best?", help="Same seeded sample (at most 1,500 common, labelled songs) for all spaces. Precision@10 excludes self. ARI/AMI compare average-linkage clusters with source genres; silhouette uses genre labels and each declared distance. These descriptive, in-sample scores are not held-out classification accuracy. Selecting the best spectrogram variant is exploratory.")
    memo = st.session_state.setdefault("hc_compare_memo", {})
    if memo.get("_store") is not store:
        spaces, missing = _spaces(explorer, store)
        common = set(store.ids).intersection(*(set(ids) for _, ids, _ in spaces.values()))
        ids = [i for i in store.ids if i in common]
        labels = eda.primary_genres(explorer.tracks, ids)
        ids = [i for i, ok in zip(ids, eda.labelled(labels)) if ok]
        ids = [ids[i] for i in eda.subsample(len(ids))]
        labels = eda.primary_genres(explorer.tracks, ids)
        rows_hc = [store.row[i] for i in ids]
        distances = {"Handcrafted (all groups)": eda.combine(
            eda.group_distance_matrices(store.z[rows_hc], store.prep["group_scales"]), {g: 1 for g in hc.GROUPS})}
        families = {"Handcrafted (all groups)": "Handcrafted (Aryan)"}
        for label, (family, space_ids, matrix) in spaces.items():
            where = {t: r for r, t in enumerate(space_ids)}
            distances[label], families[label] = eda.cosine_distance(matrix[[where[i] for i in ids]]), family
        k = int(min(10, len(ids) - 1))
        memo.clear()
        memo.update(_store=store, rows=eda.compare(distances, labels, k), families=families, k=k,
                    n=len(ids), chance=eda.chance_precision(labels), ceiling=eda.best_possible(labels, k), genres=len(set(labels)),
                    missing=missing)
    rows, families, k, chance = memo["rows"], memo["families"], memo["k"], memo["chance"]
    if len(rows) < 2:
        st.info("Only handcrafted features are computed so far. Extract CLAP/MERT (extract_features.py) and "
                "spectrograms (extract_spectrograms.py) to compare.")
        return
    for row in rows:
        row["family"] = families[row["name"]]
    # One bar per family's best version keeps the headline chart readable.
    best = {}
    for row in rows:
        best.setdefault(row["name"] if row["family"] == "AI model (Tejas)" else row["family"], row)
    shown = sorted(best.values(), key=lambda r: -r["precision"])
    winner = shown[0]
    st.write(f"Same test for every team member's representation, on the same **{memo['n']} songs**: "
             f"how many of each song's **{k} most similar songs** share its genre (precision@{k}).")
    top_cluster = max(rows, key=lambda r: r["ami"])
    a, b = st.columns(2)
    with a.container(border=True):
        st.markdown('**Most genre-consistent neighbours**')
        st.markdown('### ' + winner['name'])
        st.caption(f"Precision@{k}: {winner['precision']:.1%} · random retrieval: {chance:.1%}", help=METRICS['Genre precision@k'])
        st.caption('This measures local label consistency, not overall musical similarity.')
    with b.container(border=True):
        st.markdown('**Closest cluster-to-genre agreement**')
        st.markdown('### ' + top_cluster['name'])
        ami, ari = st.columns(2)
        ami.metric('AMI', f"{top_cluster['ami']:.3f}", help=METRICS['Adjusted mutual information'])
        ari.metric('ARI', f"{top_cluster['ari']:.3f}", help=METRICS['Adjusted Rand index'])
        st.caption('Selected by AMI. Both measures correct for chance: 0 is chance-level, 1 is identical grouping.')
        if abs(top_cluster['ami']) < .15 and abs(top_cluster['ari']) < .15:
            st.caption('Here both scores are near zero: even the highest-scoring partition aligns weakly with the genre labels.')
    with section('Genre retrieval comparison', expanded=True, explain=True, help='Compare all spaces on the same common-ID sample using each representation’s declared distance. Precision counts same-genre neighbours, excluding self.'):
        frame = pd.DataFrame([{"name": r["name"], "score": r["precision"], "family": r["family"]} for r in shown] +
                             [{"name": "Random guess", "score": chance, "family": "Random"}])
        metric_help('Genre precision@10', 'Random baseline')
        st.altair_chart(alt.Chart(frame).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("score:Q", title=f"Same-genre songs among the {k} most similar", axis=alt.Axis(format="%", tickCount=6)),
            y=alt.Y("name:N", sort="-x", title="Representation", axis=alt.Axis(labelLimit=240)),
            color=alt.Color("family:N", title=None, legend=alt.Legend(orient="bottom"),
                            scale=alt.Scale(domain=[*FAMILY_COLOURS, "Random"], range=[*FAMILY_COLOURS.values(), GREY])),
            tooltip=["name", alt.Tooltip("score:Q", format=".0%")]), width="stretch")
        if memo["ceiling"] < 0.999:
            st.caption(f"Each genre has only a few songs here, so even a perfect representation could reach at most "
                       f"{memo['ceiling']:.0%} at precision@{k}.")

    with section('Clustering agreement', expanded=True, explain=True, help='Average-linkage clusters are compared with primary genres using adjusted Rand index and adjusted mutual information, which correct agreement for chance.'):
        st.markdown("**Do automatic clusters match the genres?**")
        st.caption(f"Each representation's songs are split into {memo['genres']} "
                   "groups automatically (no genre labels used), then compared with the real genres. "
                   "Adjusted Rand index compares song-pair groupings; adjusted mutual information measures shared information. "
                   "For both, about 0 = chance-level agreement and 1 = perfect agreement; neither is accuracy.")
        cluster_shown = list({r['name']: r for r in [*shown, top_cluster]}.values())
        frame = pd.DataFrame([{"name": r["name"], "metric": m, "score": r[key], "family": r["family"]}
                              for r in cluster_shown for m, key in (("Adjusted Rand index", "ari"), ("Adjusted mutual information", "ami"))])
        metric_help('Adjusted Rand index', 'Adjusted mutual information')
        st.altair_chart(alt.Chart(frame).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("score:Q", title="Agreement with genre labels (0 = chance, 1 = identical)", scale=alt.Scale(domain=[min(0., float(frame.score.min())), 1]), axis=alt.Axis(tickCount=6)),
            y=alt.Y("name:N", sort=[r["name"] for r in sorted(cluster_shown, key=lambda r: -r["ami"])], title="Representation",
                    axis=alt.Axis(labelLimit=240)),
            yOffset="metric:N", color=alt.Color("metric:N", title=None, legend=alt.Legend(orient="bottom"),
                                                 scale=alt.Scale(range=["#91b8c8", "#ddc49a"])),
            tooltip=["name", "metric", alt.Tooltip("score:Q", format=".3f")]), width="stretch")
    st.caption(f"The highest adjusted mutual information is {top_cluster['ami']:.3f}. Values close to zero mean automatic clusters only weakly reproduce the supplied genre partition.")
    with section("All representations", help='Inspect retrieval precision, clustering agreement and genre silhouette for each available representation on the same evaluation sample.'):
        metric_help('Genre precision@k', 'Adjusted Rand index', 'Adjusted mutual information', 'Genre silhouette')
        st.dataframe([{"Representation": r["name"], "Made by": r["family"], f"Precision@{k}": r["precision"],
                       "Adjusted Rand index": r["ari"], "Adjusted mutual information": r["ami"], "Genre silhouette": r["silhouette"]} for r in rows],
                     hide_index=True,
                     column_config={f"Precision@{k}": st.column_config.ProgressColumn(min_value=0, max_value=1, format="percent"),
                                    "Adjusted Rand index": st.column_config.NumberColumn(format="%+.3f", help=METRICS["Adjusted Rand index"]),
                                    "Adjusted mutual information": st.column_config.NumberColumn(format="%+.3f", help=METRICS["Adjusted mutual information"]),
                                    "Genre silhouette": st.column_config.NumberColumn(format="%+.2f", help=METRICS["Genre silhouette"])})
        if memo["missing"]:
            st.caption("Not computed yet: " + ", ".join(memo["missing"]))
    if memo["n"] < 200:
        st.warning(f"Only {memo['n']} songs: rankings can change with the full dataset.")
    st.divider()



def render(explorer):
    from music_genome.analysis.handcrafted.ui import _store
    try:
        render_comparison(explorer, _store(explorer))
    except (ValueError, OSError) as exc:
        st.info(str(exc))
