"""Read the shared manifest and preserve stable track IDs."""
import csv
import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass
from html import unescape
from pathlib import Path

from .settings import MANIFEST, TAG_GROUPS


def file_hash(path):
    """Hash a file without loading it all into memory."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class Track:
    track_id: str
    title: str
    artist: str
    album: str
    genre_tags: tuple | None
    instrument_tags: tuple | None
    mood_tags: tuple | None
    audio_path: str
    source_audio_path: str
    excerpt_start_s: float
    excerpt_duration_s: float
    source_dataset: str
    source_track_id: str
    licence: str
    audio_sha256: str
    source_sha256: str
    excerpt_status: str

    @property
    def label(self):
        return self.title or self.track_id


def load_manifest(path=MANIFEST, verify_audio=True):
    """Reject missing audio, duplicate IDs and changed excerpts."""
    path = Path(path)
    if not path.exists():
        raise ValueError("No dataset yet. Run python scripts/download_fma.py, then python prepare_fma.py.")
    tracks = []
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            # Decode entity-escaped titles and artist names from the source records.
            for field in ("title", "artist", "album"):
                row[field] = unescape(row[field])
            for field in ("genre_tags", "instrument_tags", "mood_tags"):
                tags = json.loads(row[field] or "[]")
                if tags is None:
                    row[field] = None
                    continue
                if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
                    raise ValueError(f"Invalid tag list: {field}")
                row[field] = tuple(tags)
            for field in ("excerpt_start_s", "excerpt_duration_s"):
                row[field] = float(row[field])
            for field in ("audio_path", "source_audio_path"):
                row[field] = str((path.parent / row[field]).resolve())
            track = Track(**row)
            if not track.track_id or track.excerpt_duration_s <= 0 or track.excerpt_start_s < 0:
                raise ValueError("Invalid track ID or excerpt boundaries.")
            if verify_audio and (not Path(track.audio_path).is_file()
                                 or file_hash(track.audio_path) != track.audio_sha256):
                raise ValueError(f"Missing or changed excerpt: {track.track_id}. Prepare it again.")
            tracks.append(track)
    ids = [track.track_id for track in tracks]
    if not tracks or len(set(ids)) != len(ids):
        raise ValueError("Manifest is empty or contains duplicate track IDs.")
    return tracks


def manifest_fingerprint(tracks):
    """Tie caches to IDs, excerpt contents and preparation settings."""
    rows = sorted((t.track_id, t.audio_sha256, t.excerpt_start_s, t.excerpt_duration_s)
                  for t in tracks)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def metadata(track):
    """Give every interface the same readable details."""
    row = asdict(track)
    for key in ("genre_tags", "instrument_tags", "mood_tags"):
        row[key] = ", ".join(row[key] or ()) or "Unavailable"
    return {key: value if value != "" else "Unavailable" for key, value in row.items()}


def tag_choices(tracks, group="Genre"):
    """Count actual multi-label tags for the category dropdown."""
    if group not in TAG_GROUPS:
        raise ValueError("Unknown tag group.")
    counts = Counter(tag for track in tracks for tag in set(getattr(track, TAG_GROUPS[group]) or ()))
    return [("All tags", "")] + [(f"{tag} ({counts[tag]})", tag) for tag in sorted(counts)]


def filter_tracks(tracks, query="", tag_group="Genre", tag=""):
    """Match metadata words; this does not perform semantic search."""
    words = query.casefold().split()
    if tag_group not in TAG_GROUPS:
        raise ValueError("Unknown tag group.")
    return [t for t in tracks if (not tag or tag in (getattr(t, TAG_GROUPS[tag_group]) or ())) and all(word in " ".join(
        [t.track_id, t.title, t.artist, t.album, *(t.genre_tags or ()), *(t.instrument_tags or ()), *(t.mood_tags or ())]
    ).casefold() for word in words)]

