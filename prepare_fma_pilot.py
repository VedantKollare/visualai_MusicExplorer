"""Download only a small FMA pilot; never fetch the full 7.2 GiB audio archive."""
import argparse
import csv
import json
import zlib
from zipfile import BadZipFile
from dataclasses import asdict
from pathlib import Path

import soundfile as sf

from music_genome.audio import load_audio
from music_genome.dataset import Track, file_hash, load_manifest
from music_genome.fma import BASE, pilot_candidates, read_catalog
from music_genome.remote_zip import RemoteZip
from music_genome.settings import ROOT

def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def fetch_member(archive, member, path):
    """Reuse intact entries and publish downloads only after ZIP CRC verification."""
    info = archive.archive.getinfo(member)
    if path.exists():
        data = path.read_bytes()
        if len(data) == info.file_size and zlib.crc32(data) == info.CRC:
            return
    data = archive.read(member)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_bytes(data)
    temporary.replace(path)


def prepare(per_genre=4, seed=42):
    if not 1 <= per_genre <= 6:
        raise ValueError("Pilot only: choose 1–6 tracks per genre. Full download awaits approval.")
    root = ROOT / "data" / "fma_pilot"
    source, audio = root / "source", root / "audio"
    source.mkdir(parents=True, exist_ok=True)
    audio.mkdir(parents=True, exist_ok=True)
    # Read only the two needed tables from the metadata archive.
    with RemoteZip(BASE + "fma_metadata.zip") as archive:
        for name in ("tracks.csv", "genres.csv"):
            fetch_member(archive, f"fma_metadata/{name}", source / name)
        metadata_archive = archive.identity()
    groups = pilot_candidates(read_catalog(source), per_genre, seed)
    rows, failures, members = [], [], []
    with RemoteZip(BASE + "fma_small.zip") as archive:
        for genre, candidates in groups.items():
            accepted, artists = 0, set()
            for item in candidates:
                if accepted == per_genre:
                    break
                if item["artist_id"] in artists:
                    continue
                name = item["source_track_id"]
                path = audio / f"{name}.mp3"
                try:
                    fetch_member(archive, item["member"], path)
                    load_audio(path)  # Reject undecodable, silent or invalid clips.
                    info = sf.info(path)
                    if not 29 <= info.duration <= 31:
                        raise ValueError(f"Unexpected FMA clip duration: {info.duration:.3f}s")
                    digest = file_hash(path)
                    relative = path.relative_to(root).as_posix()
                    track = Track(f"fma_{name}", item["title"], item["artist"], item["album"],
                                  tuple(item["genre_tags"]), None, None, relative, relative, 0,
                                  min(30, info.duration), "FMA Small", name, item["licence"],
                                  digest, digest, "source_30s_mp3")
                    row = asdict(track)
                    for field in ("genre_tags", "instrument_tags", "mood_tags"):
                        row[field] = json.dumps(row[field], ensure_ascii=False)
                    rows.append(row)
                    members.append({**item, "sha256": digest, "zip_crc32": archive.archive.getinfo(item["member"]).CRC,
                                    "sample_rate": info.samplerate, "channels": info.channels})
                    artists.add(item["artist_id"])
                    accepted += 1
                    print(f"{len(rows)}/{8 * per_genre}: {genre} · {track.label}", flush=True)
                except (OSError, ValueError, RuntimeError, KeyError, zlib.error, BadZipFile) as exc:
                    failures.append({"track_id": f"fma_{name}", "error": str(exc)})
                    write_json(root / "failures.json", failures)
            if accepted != per_genre:
                raise ValueError(f"Only {accepted} valid clips for {genre}; manifest was not replaced.")
        audio_archive = archive.identity()
    # Publish the manifest only after the full pilot succeeds.
    temporary = root / "metadata.csv.tmp"
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(Track.__dataclass_fields__))
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: row["track_id"]))
    load_manifest(temporary)
    temporary.replace(root / "metadata.csv")
    report = {"dataset": "FMA Small", "pilot_tracks": len(rows), "per_genre": per_genre, "seed": seed,
              "selection": "seeded shuffle of sorted licensed IDs; unique artists within each genre",
              "unsupported_tags": ["instrument", "mood"], "audio_storage": "original MP3; no WAV duplicate",
              "integrity": "ZIP member CRC checked; local SHA-256 recorded. Full archive SHA-1 not verified for partial download.",
              "metadata_archive": metadata_archive, "audio_archive": audio_archive,
              "metadata_sha256": {name: file_hash(source / name) for name in ("tracks.csv", "genres.csv")},
              "audio_bytes": sum((root / row["audio_path"]).stat().st_size for row in rows),
              "tracks": members, "failures": failures, "full_download_authorized": False}
    write_json(root / "preparation_report.json", report)
    write_json(root / "failures.json", failures)
    print(json.dumps({key: value for key, value in report.items() if key not in ("tracks", "metadata_sha256")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--per-genre", type=int, choices=range(1, 7), default=4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    prepare(args.per_genre, args.seed)
