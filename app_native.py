"""Native Python explorer: standard-library local server, independent of UI frameworks."""
import argparse
import base64
import json
import mimetypes
import tempfile
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from music_genome.exports import grid_png
from music_genome.playback import preview_wav
from music_genome.simple_explorer import (
    REPRESENTATIONS,
    Explorer,
    collection_csv,
    initial_state,
    matching_options,
)


def make_handler(explorer, upload_directory):
    previews = {}

    def reference_audio(state):
        """Serve only references resolved by the shared query adapter."""
        reference = explorer.query_preview(state["query"])
        if reference is None:
            return None
        identity = (reference.track_id, Path(reference.audio_path).stat().st_mtime_ns)
        if identity not in previews:
            if len(previews) >= 8:
                previews.pop(next(iter(previews)))
            previews[identity] = (uuid.uuid4().hex, preview_wav(reference))
        token, _ = previews[identity]
        return {"track_id": reference.track_id, "title": reference.title, "source": reference.source,
                "duration": reference.duration, "audio": f"/query-audio?id={token}"}

    class Handler(BaseHTTPRequestHandler):
        def send(self, body, content_type, status=200, filename=None):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, value, status=200):
            self.send(json.dumps(value).encode(), "application/json", status)

        def do_GET(self):
            request = urlparse(self.path)
            if request.path == "/":
                self.send(Path(__file__).with_name("native_ui.html").read_bytes(), "text/html; charset=utf-8")
            elif request.path == "/representations":
                self.send_json(REPRESENTATIONS)
            elif request.path == "/songs":
                self.send_json(explorer.song_choices())
            elif request.path == "/tags":
                group = parse_qs(request.query).get("group", ["Genre"])[0]
                try:
                    self.send_json(explorer.tag_choices(group))
                except ValueError as exc:
                    self.send_json({"error": str(exc)}, 400)
            elif request.path == "/audio":
                track_id = parse_qs(request.query).get("id", [""])[0]
                track = explorer.lookup.get(track_id)
                if track and Path(track.audio_path).is_file():
                    self.send(Path(track.audio_path).read_bytes(),
                              mimetypes.guess_type(track.audio_path)[0] or "application/octet-stream")
                else:
                    self.send_json({"error": "Audio is unavailable."}, 404)
            elif request.path == "/query-audio":
                token = parse_qs(request.query).get("id", [""])[0]
                content = next((data for key, data in previews.values() if key == token), None)
                if content is None:
                    self.send_json({"error": "Reference preview expired. Run the query again."}, 404)
                else:
                    self.send(content, "audio/wav")
            else:
                self.send_json({"error": "Unknown resource."}, 404)

        def do_POST(self):
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 25 * 1024**2:
                    raise ValueError("Use a request or audio file smaller than 25 MB.")
                body = self.rfile.read(size)
                if self.path == "/upload":
                    path = Path(upload_directory) / f"{uuid.uuid4().hex}.audio"
                    path.write_bytes(body)
                    self.send_json({"path": str(path)})
                    return
                if self.path not in ("/view", "/export"):
                    self.send_json({"error": "Unknown action."}, 404)
                    return
                payload = json.loads(body)
                state = {**initial_state(), **payload["state"]}
                state["weights"], state["attribute_ranges"] = matching_options(
                    [state["weights"][g] for g in initial_state()["weights"]], state["attribute_ranges"])
                if self.path == "/export":
                    if payload["format"] == "csv":
                        self.send(collection_csv(explorer, state).encode("utf-8"), "text/csv; charset=utf-8",
                                  filename="music_genome_collection.csv")
                    elif payload["format"] == "png":
                        self.send(grid_png(explorer.build(state)[0]), "image/png", filename="music_genome_page.png")
                    else:
                        raise ValueError("Choose a CSV or PNG export.")
                    return
                if payload.get("action") in ("previous", "next"):
                    state = explorer.move_page(state, -1 if payload["action"] == "previous" else 1)
                elif payload.get("action") == "shuffle":
                    state = explorer.reshuffle(state)
                if "audio_query" in payload:
                    state["query"] = explorer.audio_query(**payload["audio_query"])
                    state.update(order="Similarity", page=1)
                    if state["query"]["kind"] == "example":
                        state["selected_id"] = state["query"]["value"]
                if state["model"] != "CLAP" and state["query"] and state["query"]["kind"] == "text":
                    state.update(query=None, order="Original")
                grid = explorer.build(state)[0]
                if "click" in payload:
                    clicked_grid = explorer.comparison(state) if payload.get("comparison_click") else grid
                    state["selected_id"] = (clicked_grid.track_at(*payload["click"]) if clicked_grid else None) or state["selected_id"]
                grid, summary, details, audio = explorer.build(state)
                state["page"] = grid.page
                comparison = explorer.comparison(state)
                def picture(query=False):
                    image = explorer.representation_image(state, query=query)
                    if image is None:
                        return None
                    import io
                    buffer = io.BytesIO()
                    image.save(buffer, "PNG")
                    return base64.b64encode(buffer.getvalue()).decode()

                self.send_json({"query_image": picture(True), "selected_image": picture(),
                                "matches": explorer.ranked_details(state), "image": base64.b64encode(grid_png(grid)).decode(), "state": state,
                                "pages": grid.pages, "total": grid.total, "visible": len(grid.cells),
                                "comparison_image": base64.b64encode(grid_png(comparison)).decode() if comparison else None,
                                "summary": summary, "details": details,
                                "query_preview": reference_audio(state),
                                "audio": f"/audio?id={state['selected_id']}" if audio else None})
            except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
                self.send_json({"error": str(exc)}, 400)

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        explorer = Explorer()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    with tempfile.TemporaryDirectory(prefix="music-genome-") as uploads:
        server = HTTPServer(("127.0.0.1", args.port), make_handler(explorer, uploads))
        print(f"Sound Atlas: http://127.0.0.1:{args.port} — Ctrl+C to stop", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()

