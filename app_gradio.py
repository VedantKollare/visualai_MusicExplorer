"""Lecture-style clickable canvas with shared retrieval and selected-track playback."""
import uuid

import gradio as gr

from music_genome.exports import grid_png
from music_genome.playback import preview_wav
from music_genome.settings import CACHE, LAYOUTS, ORDERS, TAG_GROUPS
from music_genome.simple_explorer import (
    REPRESENTATIONS,
    Explorer,
    collection_csv,
    hc,
    initial_state,
    matching_options,
)


def create_app():
    try:
        explorer = Explorer()
    except ValueError as exc:
        with gr.Blocks(analytics_enabled=False) as empty:
            gr.Markdown(f"# Sound Atlas\n{exc}")
        return empty

    def present(state):
        try:
            grid, summary, details, audio = explorer.build(state)
            comparison = explorer.comparison(state)
            if state.get("playback_context") == "query":
                reference = explorer.query_preview(state["query"])
                audio = gr.update(value=preview_wav(reference) if reference else None, label="Query reference")
            else:
                audio = gr.update(value=audio, label="Selected excerpt")
            return (grid.image, summary, details, audio, {**state, "page": grid.page},
                    gr.update(value=comparison.image if comparison else None, visible=comparison is not None),
                    explorer.representation_image(state, query=True), explorer.representation_image(state),
                    explorer.ranked_details(state))
        except (ValueError, OSError, RuntimeError) as exc:
            raise gr.Error(str(exc)) from exc

    def controls(model, order, layout, seed, columns, page, k, metadata_filter, state):
        state = {**state, "model": model, "order": order, "layout": layout, "seed": int(seed),
                 "columns": int(columns), "page": int(page), "k": int(k), "metadata_filter": metadata_filter}
        if model != "CLAP" and state["query"] and state["query"]["kind"] == "text":
            state.update(query=None, order="Original")
        result = present(state)
        return (*result, result[4]["order"], result[4]["page"])

    def matching(*values):
        *weights, ranges, state = values
        try:
            weights, ranges = matching_options(weights, ranges)
            return (*present({**state, "weights": weights, "attribute_ranges": ranges, "page": 1}), 1)
        except (ValueError, TypeError) as exc:
            raise gr.Error(str(exc)) from exc

    def select(state, evt: gr.SelectData):
        grid = explorer.build(state)[0]
        track_id = grid.track_at(*evt.index)
        return present({**state, "selected_id": track_id or state["selected_id"], "playback_context": "selected"})

    def select_comparison(state, evt: gr.SelectData):
        grid = explorer.comparison(state)
        track_id = grid.track_at(*evt.index) if grid else None
        return present({**state, "selected_id": track_id or state["selected_id"], "playback_context": "selected"})

    def advanced(page_size, tag_group, tag, show_path, compare, compare_layout, state):
        reset_page = any(state.get(key) != value for key, value in
                         [("page_size", int(page_size)), ("tag_group", tag_group), ("tag", tag)])
        state = {**state, "page_size": int(page_size), "tag_group": tag_group, "tag": tag,
                 "show_path": show_path, "compare": compare, "compare_layout": compare_layout}
        if reset_page:
            state["page"] = 1
        result = present(state)
        return (*result, result[4]["page"])

    def change_group(group, state):
        state = {**state, "tag_group": group, "tag": "", "page": 1}
        return (*present(state), gr.update(choices=explorer.tag_choices(group), value=""), 1)

    def navigate(step, state):
        state = explorer.move_page(state, step)
        return (*present(state), state["page"])

    def shuffle(state):
        state = explorer.reshuffle(state)
        return (*present(state), state["order"], state["seed"], state["page"])

    def export(state):
        directory = CACHE / "exports"
        directory.mkdir(parents=True, exist_ok=True)
        stem = directory / uuid.uuid4().hex
        csv_path, png_path = stem.with_suffix(".csv"), stem.with_suffix(".png")
        csv_path.write_text(collection_csv(explorer, state), encoding="utf-8")
        png_path.write_bytes(grid_png(explorer.build(state)[0]))
        return str(csv_path), str(png_path)

    def query(kind, value, state):
        if not value:
            raise gr.Error("Select a track, enter a description or upload audio first.")
        state = {**state, "query": {"kind": kind, "value": value}, "order": "Similarity", "page": 1}
        return (*present(state), "Similarity", 1)

    def audio_query(source, song_id, path, state):
        try:
            resolved = explorer.audio_query(source, song_id, path)
        except ValueError as exc:
            raise gr.Error(str(exc)) from exc
        if resolved["kind"] == "example":
            state = {**state, "selected_id": resolved["value"]}
        return query(resolved["kind"], resolved["value"], state)

    def choose_song(song_id, state):
        return present({**state, "selected_id": song_id, "playback_context": "selected"})

    def preview_reference(state):
        if explorer.query_preview(state["query"]) is None:
            raise gr.Error("Choose a library-song or uploaded-audio query first.")
        return present({**state, "playback_context": "query"})

    def query_selected(state):
        return query("example", state["selected_id"], state)

    with gr.Blocks(title="Sound Atlas", theme=gr.themes.Soft(), analytics_enabled=False) as demo:
        state = gr.State(initial_state())
        gr.Markdown("# Sound Atlas\nExplore spectrograms, handcrafted descriptors and foundation models. Select a tile to inspect and listen. Streamlit is the main application; this is the lightweight exploration interface.")
        with gr.Row():
            with gr.Column(scale=1):
                model = gr.Dropdown(REPRESENTATIONS, value="stft_pca", label="Representation")
                with gr.Accordion("Handcrafted matching options", open=False):
                    weights = [gr.Slider(0, 3, value=1, step=0.25, label=g.title()) for g in hc.GROUPS]
                    ranges = gr.Textbox(value="{}", label="Raw attribute ranges (JSON)",
                                        info='Example: {"Tempo (BPM)": [80, 140]}. Keys: ' + ", ".join(hc.ATTRIBUTES))
                    matching_button = gr.Button("Apply handcrafted options")
                order = gr.Dropdown(ORDERS, value="Original", label="Track ordering")
                layout = gr.Dropdown(LAYOUTS, value="Raster", label="Grid traversal")
                metadata_filter = gr.Textbox(label="Metadata filter", placeholder="Track, artist or tag words")
                with gr.Accordion("Browse by tag", open=False):
                    tag_group = gr.Dropdown(list(TAG_GROUPS), value="Genre", label="Tag group")
                    tag = gr.Dropdown(explorer.tag_choices(), value="", label="Tag (track count)")
                seed = gr.Number(42, precision=0, label="Random seed")
                shuffle_button = gr.Button("Shuffle again")
                columns = gr.Slider(2, 6, value=4, step=1, label="Columns")
                page_size = gr.Dropdown([8, 16, 32, 64], value=16, label="Tracks per page")
                page = gr.Number(1, precision=0, minimum=1, label="Page")
                with gr.Row():
                    previous = gr.Button("← Previous page")
                    next_page = gr.Button("Next page →")
                with gr.Accordion("Compare layouts", open=False):
                    show_path = gr.Checkbox(label="Show numbered scan path", value=False)
                    compare = gr.Checkbox(label="Show a second layout", value=False)
                    compare_layout = gr.Dropdown(LAYOUTS, value="Hilbert", label="Second traversal")
                k = gr.Slider(1, 64, value=8, step=1, label="Nearest neighbours K")
                apply = gr.Button("Apply view")
                example = gr.Button("Find neighbours of selected track", variant="primary")
                description = gr.Textbox(interactive=False, label="CLAP music description", placeholder="Slow instrumental jazz with piano")
                text_search = gr.Button("Search by description", interactive=False)
                source = gr.Radio(["Library song", "Audio file"], value="Library song", label="Audio query source")
                song = gr.Dropdown(explorer.song_choices(), label="Choose a library song", filterable=True,
                                   value=None, allow_custom_value=False)
                upload = gr.Audio(type="filepath", label="Audio query (first 30 seconds)",
                                  sources=["upload"], visible=False)
                audio_search = gr.Button("Search by audio")
                reference_button = gr.Button("Preview query reference")
                audio = gr.Audio(label="Listen to selected excerpt or query", interactive=False)
                reset = gr.Button("Reset collection and query")
                with gr.Accordion("Export this view", open=False):
                    export_button = gr.Button("Prepare CSV and PNG downloads")
                    csv_download = gr.File(label="Filtered collection / ranked results CSV")
                    png_download = gr.File(label="Current page PNG")
            with gr.Column(scale=3):
                status = gr.Textbox(label="Current view", interactive=False)
                with gr.Row():
                    canvas = gr.Image(label="Click a track · mint = selected · gold = retrieved", type="pil",
                                      interactive=False, show_download_button=True)
                    comparison_canvas = gr.Image(label="Same tracks · second traversal", type="pil",
                                                 interactive=False, visible=False)
                with gr.Row():
                    query_image = gr.Image(label="Query representation · spectrogram / fingerprint", type="pil", interactive=False)
                    selected_image = gr.Image(label="Selected result representation", type="pil", interactive=False)
                ranked = gr.JSON(label="Ranked matches · cosine higher / handcrafted distance lower")
                details = gr.JSON(label="Selected track metadata")
        outputs = [canvas, status, details, audio, state, comparison_canvas, query_image, selected_image, ranked]
        demo.load(present, state, outputs)
        matching_button.click(matching, weights + [ranges, state], outputs + [page])
        inputs = [model, order, layout, seed, columns, page, k, metadata_filter, state]
        apply.click(controls, inputs, outputs + [order, page])
        model.change(controls, inputs, outputs + [order, page])
        canvas.select(select, state, outputs)
        comparison_canvas.select(select_comparison, state, outputs)
        advanced_inputs = [page_size, tag_group, tag, show_path, compare, compare_layout, state]
        for component in [page_size, tag, show_path, compare, compare_layout]:
            component.input(advanced, advanced_inputs, outputs + [page])
        tag_group.input(change_group, [tag_group, state], outputs + [tag, page])
        previous.click(lambda s: navigate(-1, s), state, outputs + [page])
        next_page.click(lambda s: navigate(1, s), state, outputs + [page])
        shuffle_button.click(shuffle, state, outputs + [order, seed, page])
        export_button.click(export, state, [csv_download, png_download])
        example.click(query_selected, state, outputs + [order, page])
        text_search.click(lambda text, s: query("text", text, s), [description, state], outputs + [order, page])
        audio_search.click(audio_query, [source, song, upload, state], outputs + [order, page])
        reference_button.click(preview_reference, state, outputs)
        song.change(choose_song, [song, state], outputs)
        source.change(lambda value: (gr.update(visible=value == "Library song"),
                                      gr.update(visible=value == "Audio file")), source, [song, upload])
        model.change(lambda value: (gr.update(interactive=value == "CLAP"), gr.update(interactive=value == "CLAP")),
                     model, [description, text_search])
        # Reset the controls and state together to prevent stale query settings.
        reset.click(lambda: (*present(initial_state()), "stft_pca", "Original", "Raster", "", 42, 4, 1, 8,
                            "Library song", None, None, 16, "Genre",
                            gr.update(choices=explorer.tag_choices(), value=""), False, False, "Hilbert", None, None, *([1.0] * len(hc.GROUPS)), "{}"),
                    outputs=outputs + [model, order, layout, metadata_filter, seed, columns, page, k,
                                       source, song, upload, page_size, tag_group, tag, show_path,
                                       compare, compare_layout, csv_download, png_download] + weights + [ranges])
    return demo


if __name__ == "__main__":
    create_app().queue(default_concurrency_limit=1).launch(server_name="127.0.0.1", max_file_size="25mb")

