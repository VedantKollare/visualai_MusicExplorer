"""Render the measured study without loading models, recordings or large arrays."""
from music_genome.ui.takeaway import takeaway
from music_genome.ui.help import section, question_section, metric_help, METRICS
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from music_genome.dataset import manifest_fingerprint
from .charts import metric_panels, edit_comparison, precision_change
from music_genome.atlas_sources import representation_label
from music_genome.spectro import transforms, descriptors

REPORT = Path(__file__).with_name("results.json")
DESIGN = """We drew 250 distinct songs uniformly from labelled tracks present in every space (seed 42).
Each song received one randomly assigned edit, with 50 songs per edit. Every representation saw the same rendition.
Gain attenuates by 3–15 dB. Pitch shifts by 1–3 semitones in either direction. Tempo speeds up by
1.07–1.20× or slows by its reciprocal while preserving pitch. White noise has a signal-to-noise ratio of
12–25 dB. An eighth-order low-pass filter removes highs above a cutoff drawn between 1.8 and 4.5 kHz.
Processing uses the original excerpt and the usual 30-second input cap, so slower versions can lose their ending.
The clean gallery, model weights, PCA bases and handcrafted preprocessing stay fixed."""


def render_metrics(frame, per_edit=False):
    """Attach metric help to each panel heading without repeating its label."""
    for column, (title, metric, chart) in zip(st.columns(3), metric_panels(frame, per_edit)):
        with column:
            st.markdown("**" + title + "**", help=METRICS[metric])
            st.altair_chart(chart, width="stretch")


def representation_details(frame, examples, report, name):
    """One detail renderer serves every cached representation."""
    selected = frame[(frame.space == name) & (frame.edit != "All")].copy()
    render_metrics(selected, per_edit=True)
    weakest = selected.loc[selected.identity.idxmin()]
    takeaway(f"For this space, {weakest.edit} gives the lowest original recovery ({weakest.identity:.1%}); genre precision changes by {100*weakest.precision_change:+.1f} percentage points. Identity and genre stability can diverge.")
    st.caption("Gold ticks mark clean genre precision; bars show precision after editing. Hover for exact values.")
    table = pd.DataFrame({"Audio edit": selected.edit, "Recovered": selected.identity,
        "Neighbours retained": selected.overlap, "Clean P@10": selected.clean_precision,
        "Edited P@10": selected.changed_precision, "Change (pp)": 100 * selected.precision_change,
        "Relative drift": selected.relative_drift,
        "95% interval (pp)": selected.change_ci95.map(lambda v: f"{100*v[0]:+.1f} to {100*v[1]:+.1f}")})
    st.dataframe(table.round(3), hide_index=True, width="stretch")
    st.caption(f"Unchanged re-encoding drift {report['sham_relative_drift'][name]:.4f}. Relative drift divides the edit-to-original distance by the median distance to other songs. One means a typical between-song distance.")
    st.markdown("**Songs with the largest movement**")
    st.dataframe(examples[examples.space == name].drop(columns="space").round(3), hide_index=True)


def representation_tabs(frame, report):
    """Show one space at a time, with spectrogram variants grouped together."""
    names=list(frame.space.unique())
    families=[name for name in ['CLAP','MERT','Handcrafted'] if name in names]
    if any('_' in name for name in names):
        families.append('Spectrogram')
    if st.session_state.get('stability_representation') not in families:
        st.session_state.stability_representation=families[0]
    tabs=st.tabs(families,key='stability_representation',on_change='rerun')
    for tab,family in zip(tabs,families):
        if not tab.open:
            continue
        with tab:
            name=family
            if family=='Spectrogram':
                transform_options=[t for t in transforms.TRANSFORMS if any(n.startswith(t+'_') for n in names)]
                if st.session_state.get('stability_transform') not in transform_options:
                    st.session_state.stability_transform=transform_options[0]
                transform_column,descriptor_column=st.columns(2)
                transform=transform_column.selectbox('Spectrogram transform',transform_options,format_func=transforms.LABELS.get,
                    key='stability_transform',help='Select the cached time-frequency transform. Every variant uses the same clean and edited recordings.')
                descriptor_options=[d for d in ['pca','pixels','hog','lbp'] if transform+'_'+d in names]
                if st.session_state.get('stability_descriptor') not in descriptor_options:
                    st.session_state.stability_descriptor=descriptor_options[0]
                descriptor=descriptor_column.selectbox('Spectrogram descriptor',descriptor_options,format_func=descriptors.LABELS.get,
                    key='stability_descriptor',help='Compare frozen PCA coordinates, pooled intensity pixels, HOG gradients or LBP texture. This selects saved results; no representation is refitted.')
                name=transform+'_'+descriptor
            representation_details(frame,pd.DataFrame(report['examples']),report,name)


def render(explorer):
    st.subheader("How stable is retrieval after an audio edit?", help="Purpose: measure whether edits preserve song identity, nearby songs and genre structure. The same 250 clean recordings form the fixed search gallery for every space. Each recording receives one random edit; its edited vector queries that clean gallery. This separates identity recovery from useful neighbourhood and genre stability. Expand the design for edit ranges and distance definitions.")
    if not REPORT.exists():
        st.info("Prepare the study with python scripts/analyse_stability.py.")
        return
    report = json.loads(REPORT.read_text())
    if report["manifest"] != manifest_fingerprint(explorer.tracks):
        st.info("The saved study uses a different reference catalog.")
        return
    frame = pd.DataFrame(report["paired"])
    st.write('We edit one property of each of 250 randomly chosen recordings, then use the edited audio to query the original 250-song library. Each representation receives exactly the same edited recordings.')
    st.caption('Five edits, 50 songs each: gain reduction, pitch shift, tempo change, added noise and low-pass filtering. Models, PCA bases and descriptor scaling stay fixed.')
    st.write('Three outcomes separate the questions: does the original recording rank first; how many clean top-ten neighbours remain; and how many retrieved songs still share the query genre?')
    pooled = frame[frame.edit == "All"]
    identity_leader = pooled.loc[pooled.identity.idxmax()]
    genre_leader = pooled.loc[pooled.changed_precision.idxmax()]
    with section("Sample, audio edits and distance metrics", help='A seeded draw of 250 songs is randomly assigned five edits, 50 songs per edit. Every representation receives the same edited audio for each song.'):
        st.write(DESIGN)
        st.write("Distance is 1 − cosine for foundation and spectrogram vectors. Handcrafted uses the mean of its six calibrated group distances. Rankings here measure representation geometry before any spectrogram hub correction.")
        st.write("Different edits use different random groups. Compare spaces within an edit on exactly the same songs. Genre results use the first FMA genre tag. Multiple songs can share an artist.")
        st.dataframe(pd.Series(report["genre_counts"], name="Songs").rename_axis("Genre"), width="stretch")
    with question_section('Do audio edits preserve song identity and genre neighbours?', results='Recovery and retrieval results', help='Recovery is rank-one retrieval of the original among 250 clean songs. Retention is the fraction of the clean top-ten neighbours retained. Genre precision counts same-genre results after self exclusion.'):
        render_metrics(pooled)
        st.caption("All 250 edited queries. Each row shows the same representation across three percentage scales. Gold ticks mark clean genre precision; the green bars show edited precision.")
        st.markdown('**Identity recovery and genre retrieval favour different spaces**')
        takeaway(f"{representation_label(identity_leader.space)} recovers {round(identity_leader.identity * identity_leader.songs)} of 250 originals. {representation_label(genre_leader.space)} has the highest edited genre precision ({genre_leader.changed_precision:.1%}, versus {report['chance_precision']:.1%} random retrieval). Recovering a recording and retrieving its genre are different criteria.")
    with question_section('Does genre retrieval get worse after editing?', results='Genre precision changes', expanded=False, help='Subtract clean genre precision from edited precision for the same queries. Whiskers are 95% paired query-bootstrap intervals with a fixed clean gallery.'):
        metric_help('Precision change', '95% interval')
        st.altair_chart(precision_change(frame), width="stretch")
        takeaway(f"{int((pooled.precision_change < 0).sum())} of {len(pooled)} spaces lose mean genre precision after editing. The paired intervals distinguish estimated losses from changes compatible with sampling variation.")
        st.caption("Negative changes mean lower genre precision after editing. Whiskers show paired 95% bootstrap intervals.")
    with question_section('Which audio edits change retrieval most?', results='Audio edit comparison', expanded=False, help='Compare the same 50 edited queries across representations within each modification. Different modifications use different randomly assigned groups.'):
        metric_help('Original song recovery', 'Neighbour retention', 'Precision change')
        st.altair_chart(edit_comparison(frame), width="stretch")
        edit_means = frame[frame.edit.ne('All')].groupby('edit').identity.mean()
        takeaway(f"Across spaces, {edit_means.idxmin()} has the lowest mean original-song recovery. Edits use different song groups, so this comparison is descriptive.")
        st.caption("Each column uses the same 50 edited songs across representations. Hover over a cell for the measured value.")
    with question_section('Which edits affect each representation most?', results='Representation details',
            help='Inspect per-edit recovery, top-ten neighbour retention and genre precision for one space. Each edit uses the same 50 songs across spaces; different edits use different song groups. Relative drift divides edit-to-original distance by typical between-song distance. Examples select the largest measured drift.'):
        representation_tabs(frame,report)

    with question_section('Do genre clusters survive a mixture of edits?', results='Clustering results', expanded=False, help='Average-linkage clustering partitions all 250 songs into eight groups using each space’s distance, once with clean audio and once with every song edited. Adjusted Rand index compares song-pair assignments with genres and between partitions, correcting for chance: one is identical grouping and zero is chance-level agreement.'):
        clusters = pd.DataFrame(report["clusters"]).rename(columns={"space":"Representation","clean_ari":"Clean vs genre",
            "edited_ari":"Edited vs genre","partition_agreement":"Clean vs edited clusters",
            "largest_clean_cluster":"Largest clean cluster (songs)", "largest_edited_cluster":"Largest edited cluster (songs)"})
        st.caption("Read the first two columns for genre grouping. Clean vs edited compares the partitions directly. The largest-cluster sizes show whether most songs collapsed into one group.")
        takeaway('Cluster-to-genre agreement and clean-to-edited partition agreement answer different questions: an edit can preserve a partition that already aligns poorly with genre.')
        st.dataframe(clusters.round(3), hide_index=True, width="stretch")
    with section("All representation results and sampled songs", help='Download the measured per-edit summary and exact song IDs, edit strengths and seeds used in the stability experiment.'):
        st.dataframe(frame[frame.edit == "All"][["space","relative_drift","identity","overlap","clean_precision","changed_precision"]].round(3), hide_index=True)
        st.download_button("Download per-edit metrics (CSV)", frame.to_csv(index=False), "stability_metrics.csv")
        st.download_button("Download song IDs and exact edits (CSV)", pd.DataFrame(report["sample"]).to_csv(index=False), "stability_sample.csv")
