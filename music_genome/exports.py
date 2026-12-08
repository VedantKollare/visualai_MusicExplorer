"""Export the same filtered, ordered collection that the explorer displays."""
import csv
import io


def grid_png(grid):
    """Export just the visible page, keeping the download bounded."""
    buffer = io.BytesIO()
    grid.image.save(buffer, "PNG")
    return buffer.getvalue()


def collection_csv(explorer, state):
    """Include IDs, metadata and real retrieved scores across all result pages."""
    ids, matches = explorer.collection(state)
    ranks = {track_id: (i + 1, score) for i, (track_id, score) in enumerate(matches or [])}
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(["view_position", "track_id", "title", "artist", "genre_tags", "instrument_tags",
                     "mood_tags", "similarity_rank", "cosine_similarity", "model", "query_type", "licence"])
    for position, track_id in enumerate(ids, 1):
        track = explorer.lookup[track_id]
        rank_value, score = ranks.get(track_id, ("", ""))
        writer.writerow([position, track_id, track.title, track.artist, " | ".join(track.genre_tags or ()),
                         " | ".join(track.instrument_tags or ()), " | ".join(track.mood_tags or ()), rank_value,
                         score, state["model"], (state.get("query") or {}).get("kind", "none"), track.licence])
    return buffer.getvalue()
