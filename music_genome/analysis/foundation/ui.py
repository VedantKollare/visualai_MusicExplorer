"""Explain measured foundation-model results without loading a model during UI reruns."""
from music_genome.ui.help import section, METRICS
import json
import streamlit as st
from music_genome.ui.about import about_tab
from music_genome.dataset import manifest_fingerprint, file_hash
from music_genome.features import cache_path
from music_genome.settings import CACHE, AUDIO_ENABLED
from .charts import heatmap
from .lab_ui import listening, semantic_ui
from music_genome.ui.song_picker import pick_song


@st.cache_data(show_spinner=False)
def read_report(path, modified):
    return json.loads(path.read_text())


@st.cache_data(show_spinner=False)
def cached_hash(path, modified):
    return file_hash(path)


def model_result(explorer, name):
    path = CACHE / "analysis/foundation.json"
    if not path.exists():
        st.info("Prepare the reference analysis once, then reopen this tab.")
        st.code(".venv/bin/python scripts/analyse_foundation.py")
        return
    report = read_report(path, path.stat().st_mtime_ns)
    if report["manifest_sha256"] != manifest_fingerprint(explorer.tracks):
        st.warning("Analysis refers to a different catalog. Run scripts/analyse_foundation.py again.")
        return
    result = report["models"][name]
    source = cache_path(name)
    if not source.exists() or cached_hash(source, source.stat().st_mtime_ns) != result["feature_sha256"]:
        st.warning("Feature cache changed. Regenerate this analysis.")
        return
    return result


def render(explorer, name):
    result = model_result(explorer, name)
    if result is None:
        return
    about_tab(name, 'CLAP aligns audio and text in a shared vector space. These studies inspect cached audio features, English prompt alignment and retrieval.' if name=='CLAP' else 'MERT represents audio using duration-weighted means of frame embeddings. These studies inspect vector retrieval and genre prediction; no text encoder is used.')
    probe = result["artist_probe"]
    labels = ["Vector navigation", "Genre prediction"]
    if name == "CLAP": labels.append("Language correspondence")
    sections = st.tabs(labels, key=f"{name}_analysis_detail", on_change="rerun")
    navigation, prediction = sections[:2]
    correspondence = sections[2] if name == "CLAP" else None
    if navigation.open:
        with navigation:
            listening(explorer, name, result)
    if prediction.open:
        with prediction:
            with section('Genre prediction', expanded=True, help='A linear logistic classifier predicts primary genre from frozen embeddings. Entire artists are assigned to train or test. Balanced accuracy averages recall across genres.'):
                st.subheader("How accurately can a classifier predict genre?", help="Purpose: test whether genre information is linearly recoverable from frozen embeddings. Entire artist groups are assigned to training or test (75/25 of groups, seed 42), so recordings by a known artist cannot appear on both sides. Fit logistic regression with C=1 and inverse-frequency class weights, then predict primary genre on test songs; no test tuning. Balanced accuracy averages per-genre recall; macro F1 averages per-genre precision/recall harmonic means. This is one held-out classification split, not unsupervised clustering. Missing artist names get track-specific groups and can conceal identity overlap.")
                st.caption("A linear classifier predicts primary genre from frozen audio embeddings.")
                if "unavailable" in probe:
                    st.info(probe["unavailable"])
                else:
                    a,b = st.columns(2)
                    a.metric("Balanced accuracy", f"{probe['balanced_accuracy']:.1%}", help=METRICS["Balanced accuracy"])
                    b.metric("Macro F1", f"{probe['macro_f1']:.3f}", help=METRICS["Macro F1"])
                    st.caption(f"The classifier recovers {probe['balanced_accuracy']:.1%} of each genre on average on this held-out split. This measures accessible genre information, rather than cluster quality.")
                    st.caption(f"{probe['train_tracks']:,} training / {probe['test_tracks']:,} test songs · known artist overlap: {probe['artist_overlap']}")
                    heatmap(probe["confusion"], probe["genres"], "Row-normalised test confusion: columns are predicted genre.", True)
                    if probe["missing_training_genres"]:
                        st.warning("Genres absent from training: " + ", ".join(probe["missing_training_genres"]))
    if correspondence is not None and correspondence.open:
        with correspondence:
            language = result.get("language")
            if not language:
                st.info("Run scripts/analyse_foundation.py without --without-language to prepare the CLAP text analysis.")
                return
            with section('Text/audio genre alignment', expanded=True, help='CLAP averages and normalizes three text prompts per candidate genre. The genre with highest audio–text cosine is the zero-shot prediction.'):
                st.subheader("Do genre descriptions correspond to audio?", help="Question: can a song be assigned a genre using only English descriptions, without fitting a genre classifier? Encode three fixed descriptions for each of the eight source genres with the same CLAP checkpoint as the audio. Average and L2-normalise the three text vectors per genre; the greatest audio–text cosine gives the predicted genre. Balanced accuracy is mean recall over true genres; macro F1 weights genre F1 scores equally. This is closed-candidate zero-shot classification, not free-form captioning. Label vocabulary, prompt wording and unknown pretraining overlap limit interpretation; only English is tested.")
                a,b,c = st.columns(3)
                a.metric("Zero-shot balanced accuracy", f"{language['balanced_accuracy']:.1%}", help=METRICS["Balanced accuracy"])
                b.metric("Zero-shot macro F1", f"{language['macro_f1']:.3f}", help=METRICS["Macro F1"])
                c.metric("Median top-two cosine margin", f"{language['median_top_two_margin']:.3f}", help="For each song, subtract the second-highest candidate-genre cosine from the highest, then take the median over songs. A small margin means the top two genre descriptions are similarly aligned. A large margin need not mean the winner is correct; this is not a probability.")
                st.caption(f"English genre descriptions reach {language['balanced_accuracy']:.1%} balanced accuracy without fitting a classifier. The remaining errors show that audio–text alignment does not cleanly separate every genre.")
                heatmap(language["confusion"], language["genres"], "Row-normalised zero-shot confusion: columns are text-predicted genre.", True)
                heatmap(language["mean_cosine_by_genre"], language["genres"], "Mean audio/text cosine: source audio genres versus candidate text genres.")
            with section('Text-to-audio genre retrieval', expanded=True, help='Each ensemble genre text vector ranks all songs by cosine. Precision@10 compares top-ten source-genre matches with that genre’s corpus frequency.'):
                st.subheader("Can a genre description retrieve matching songs?", help="Reverse direction: each ensemble genre text vector ranks all reference songs by cosine. Precision@10 counts source-genre matches in the top ten; the per-genre random baseline is its corpus frequency. No classifier or genre-specific threshold is fitted.")
                retrieval = language.get("text_retrieval", [])
                st.dataframe(retrieval, hide_index=True)
                if retrieval:
                    improved = sum(r['precision_at_10'] > r['random_baseline'] for r in retrieval)
                    st.caption(f"{improved} of {len(retrieval)} genre prompts retrieve more same-genre songs than their frequency baseline. Performance still depends on which genre is requested.")
            with section('Prompt wording sensitivity', expanded=True, help='Hold the audio library and genre vocabulary fixed while changing the prompt template. Compare balanced accuracy and prediction agreement.'):
                st.subheader("How much does wording matter?", help="Hold audio vectors and candidate genres fixed; change only the sentence template around each genre name. Balanced accuracy is mean recall over genres, so larger genres do not dominate. Agreement is the fraction of song predictions matching the averaged-template prediction. Different results reveal wording sensitivity. The three prompts are exploratory, not an independently selected best prompt set.")
                st.dataframe(language["templates"], hide_index=True)
                scores = [r['balanced_accuracy'] for r in language['templates']]
                st.caption(f"Changing only prompt wording moves balanced accuracy from {min(scores):.1%} to {max(scores):.1%}. Prompt choice is part of the evaluation, even with frozen embeddings.")
                with section("Exact genre prompts", help='These are the exact text templates used to encode candidate genres with the pinned CLAP text encoder.'):
                    st.write(language["prompts"])
            with section('Musical descriptions and contrasts', expanded=True, help='Compare retrieval under paired prompts and composed descriptions. Top-twenty overlap measures ranking changes; independent attribute labels would be needed for attribute accuracy.'):
                st.subheader("What do musical descriptions retrieve?", help="Top-eight full-library audio matches by CLAP text/audio cosine. These examples concern vocals, instruments, pace and timbre. There are no independent instrument/mood annotations here, so no accuracy is claimed for these attributes.")
                semantic_ui(explorer, result)
                with section("Other descriptive listening examples", help='Inspect top-eight CLAP audio matches for fixed text descriptions. Cosine measures alignment in the shared audio–text space.'):
                    for item in language["descriptions"]:
                        with section(item["prompt"], help='Inspect top-eight CLAP audio matches for fixed text descriptions. Cosine measures alignment in the shared audio–text space.'):
                            st.dataframe(item["results"], hide_index=True)
                            ids = [row["track_id"] for row in item["results"]]
                            if AUDIO_ENABLED:
                                selected = pick_song(explorer,"Listen to a retrieved example","language_"+item["prompt"],ids=ids,index=0)
                                st.audio(explorer.lookup[selected].audio_path)
