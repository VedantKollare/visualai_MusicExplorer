"""Explain measured foundation-model results without loading a model during UI reruns."""
from music_genome.ui.takeaway import takeaway
from music_genome.ui.help import section, question_section, METRICS
import json
import streamlit as st
from music_genome.ui.about import about_tab
from music_genome.dataset import manifest_fingerprint, file_hash
from music_genome.features import cache_path
from music_genome.settings import CACHE, AUDIO_ENABLED
from .charts import heatmap, genre_predictions
from .lab_ui import semantic_ui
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


PREDICTION_HELP = 'Purpose: test whether genre information is linearly recoverable from frozen embeddings. Entire artist groups are assigned to training or test (75/25 of groups, seed 42), so recordings by a known artist cannot appear on both sides. Fit logistic regression with C=1 and inverse-frequency class weights, then predict primary genre on test songs; no test tuning. Balanced accuracy averages per-genre recall; macro F1 averages per-genre precision/recall harmonic means. This is one held-out classification split, not unsupervised clustering. Missing artist names get track-specific groups and can conceal identity overlap.'


def prediction(explorer, name=None):
    """Lead with the question, then choose a model and optionally inspect a genre."""
    st.subheader('How accurately can a classifier predict genre?', help=PREDICTION_HELP)
    st.caption('A linear classifier predicts primary genre from frozen audio embeddings. The test recordings come from artists excluded from training.')
    if name is None:
        name = st.selectbox('Representation', ['CLAP','MERT'], key='probe_model',
            help='Choose the frozen audio embedding used by the same artist-held-out logistic-regression evaluation: CLAP or MERT. Changing this view reads saved results.')
    result = model_result(explorer,name)
    if result is None:
        return
    probe = result['artist_probe']
    with section('Genre prediction results', expanded=True, help=PREDICTION_HELP):
        if 'unavailable' in probe:
            st.info(probe['unavailable'])
            return
        a,b = st.columns(2)
        a.metric('Balanced accuracy', f"{probe['balanced_accuracy']:.1%}", help=METRICS['Balanced accuracy'])
        b.metric('Macro F1', f"{probe['macro_f1']:.3f}", help=METRICS['Macro F1'])
        takeaway(f"The classifier recovers {probe['balanced_accuracy']:.1%} of each genre on average on this held-out split. This measures accessible genre information, rather than cluster quality.")
        st.caption(f"{probe['train_tracks']:,} training / {probe['test_tracks']:,} test songs · known artist overlap: {probe['artist_overlap']}")
        heatmap(probe['confusion'], probe['genres'], 'Row-normalised test confusion: columns are predicted genre.', True)
        genre = st.selectbox('Inspect a genre', probe['genres'], index=None, key='probe_genre',
            placeholder='Choose a genre to inspect its predictions…',
            help='Choose the true genre of held-out recordings. The detail chart shows how often the classifier assigned each predicted genre. This only changes the displayed detail; it does not retrain the classifier or change the overall scores.')
        if genre is not None:
            genre_predictions(probe,genre)
        if probe['missing_training_genres']:
            st.warning('Genres absent from training: '+', '.join(probe['missing_training_genres']))


def render(explorer, name=None, study=None):
    if study!='language':
        prediction(explorer,name)
        return
    result = model_result(explorer,name)
    if result is None:
        return
    if study == 'language':
        language = result.get("language")
        if not language:
            st.info("Run scripts/analyse_foundation.py without --without-language to prepare the CLAP text analysis.")
            return
        with question_section('Do genre descriptions correspond to audio?', results='Genre alignment results', help='Question: can a song be assigned a genre using only English descriptions, without fitting a genre classifier? Encode three fixed descriptions for each of the eight source genres with the same CLAP checkpoint as the audio. Average and L2-normalise the three text vectors per genre; the greatest audio–text cosine gives the predicted genre. Balanced accuracy is mean recall over true genres; macro F1 weights genre F1 scores equally. This is closed-candidate zero-shot classification, not free-form captioning. Label vocabulary, prompt wording and unknown pretraining overlap limit interpretation; only English is tested.'):
            about_tab(name, 'CLAP aligns audio and text in a shared vector space. These studies inspect cached audio features, English prompt alignment and retrieval.' if name=='CLAP' else 'MERT represents audio using duration-weighted means of frame embeddings. These studies inspect vector retrieval and genre prediction; no text encoder is used.')

            a,b,c = st.columns(3)
            a.metric("Zero-shot balanced accuracy", f"{language['balanced_accuracy']:.1%}", help=METRICS["Balanced accuracy"])
            b.metric("Zero-shot macro F1", f"{language['macro_f1']:.3f}", help=METRICS["Macro F1"])
            c.metric("Median top-two cosine margin", f"{language['median_top_two_margin']:.3f}", help="For each song, subtract the second-highest candidate-genre cosine from the highest, then take the median over songs. A small margin means the top two genre descriptions are similarly aligned. A large margin need not mean the winner is correct; this is not a probability.")
            takeaway(f"English genre descriptions reach {language['balanced_accuracy']:.1%} balanced accuracy without fitting a classifier. The remaining errors show that audio–text alignment does not cleanly separate every genre.")
            heatmap(language["confusion"], language["genres"], "Row-normalised zero-shot confusion: columns are text-predicted genre.", True)
            heatmap(language["mean_cosine_by_genre"], language["genres"], "Mean audio/text cosine: source audio genres versus candidate text genres.")
        with question_section('Can a genre description retrieve matching songs?', results='Genre retrieval results', help='Reverse direction: each ensemble genre text vector ranks all reference songs by cosine. Precision@10 counts source-genre matches in the top ten; the per-genre random baseline is its corpus frequency. No classifier or genre-specific threshold is fitted.'):
            retrieval = language.get("text_retrieval", [])
            st.dataframe(retrieval, hide_index=True)
            if retrieval:
                improved = sum(r['precision_at_10'] > r['random_baseline'] for r in retrieval)
                takeaway(f"{improved} of {len(retrieval)} genre prompts retrieve more same-genre songs than their frequency baseline. Performance still depends on which genre is requested.")
        with question_section('How much does wording matter?', results='Prompt wording results', help='Hold audio vectors and candidate genres fixed; change only the sentence template around each genre name. Balanced accuracy is mean recall over genres, so larger genres do not dominate. Agreement is the fraction of song predictions matching the averaged-template prediction. Different results reveal wording sensitivity. The three prompts are exploratory, not an independently selected best prompt set.'):
            st.dataframe(language["templates"], hide_index=True)
            scores = [r['balanced_accuracy'] for r in language['templates']]
            takeaway(f"Changing only prompt wording moves balanced accuracy from {min(scores):.1%} to {max(scores):.1%}. Prompt choice is part of the evaluation, even with frozen embeddings.")
            with section("Exact genre prompts", help='These are the exact text templates used to encode candidate genres with the pinned CLAP text encoder.'):
                st.write(language["prompts"])
        with question_section('What do musical descriptions retrieve?', results='Musical description results', help='Top-eight full-library audio matches by CLAP text/audio cosine. These examples concern vocals, instruments, pace and timbre. There are no independent instrument/mood annotations here, so no accuracy is claimed for these attributes.'):
            semantic_ui(explorer, result)
            with section("Other descriptive listening examples", help='Inspect top-eight CLAP audio matches for fixed text descriptions. Cosine measures alignment in the shared audio–text space.'):
                for item in language["descriptions"]:
                    with section(item["prompt"], help='Inspect top-eight CLAP audio matches for fixed text descriptions. Cosine measures alignment in the shared audio–text space.'):
                        st.dataframe(item["results"], hide_index=True)
                        ids = [row["track_id"] for row in item["results"]]
                        if AUDIO_ENABLED:
                            selected = pick_song(explorer,"Listen to a retrieved example","language_"+item["prompt"],ids=ids,index=0)
                            st.audio(explorer.lookup[selected].audio_path)
