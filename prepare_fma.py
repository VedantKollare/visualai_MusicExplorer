"""Build the shared catalog from the verified, complete FMA Small download."""
import argparse
import csv
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import soundfile as sf

from music_genome.audio import load_audio
from music_genome.dataset import Track, file_hash, load_manifest, manifest_fingerprint
from music_genome.downloads import sha1
from music_genome.fma import ARCHIVES, read_catalog
from music_genome.settings import ROOT


def prepare(root):
    """Keep all original IDs in an inventory; publish only validated playable clips."""
    root = Path(root).resolve()
    report = json.loads((root / "download_report.json").read_text())
    if report.get("downloaded_tracks") != 8000 or report.get("verified") is not True:
        raise ValueError("Run python scripts/download_fma.py before preparing the catalog.")
    if report.get("archive_sha1") != ARCHIVES:
        raise ValueError("Download report differs from the official FMA release checksums.")
    for name, checksum in ARCHIVES.items():
        if sha1(root / "archives" / name) != checksum:
            raise ValueError(f"Archive changed since download: {name}")
    valid, inventory, exclusions = [], [], []
    catalog = sorted(read_catalog(root / "source", include_unlicensed=True), key=lambda row: row["source_track_id"])
    if len(catalog) != 8000:
        raise ValueError("Expected 8,000 source metadata rows.")
    for index, item in enumerate(catalog, 1):
        track_id = "fma_" + item["source_track_id"]
        path = root / "audio" / (item["source_track_id"] + ".mp3")
        entry = {"track_id": track_id, "title": item["title"], "artist": item["artist"],
                 "genre_top": item["genre_top"], "licence": item["licence"],
                 "audio_path": path.relative_to(root).as_posix(), "status": "valid", "error": ""}
        try:
            if not item["licence"]:
                raise ValueError("Track licence is missing in the official metadata.")
            audio, rate = load_audio(path)
            info = sf.info(path)
            digest = file_hash(path)
            track = Track(track_id, item["title"], item["artist"], item["album"], tuple(item["genre_tags"]),
                          None, None, entry["audio_path"], entry["audio_path"], 0, len(audio) / rate,
                          "FMA Small", item["source_track_id"], item["licence"], digest, digest,
                          "short" if info.duration < 29 else "source_30s_mp3")
            row = asdict(track)
            for field in ("genre_tags", "instrument_tags", "mood_tags"):
                row[field] = json.dumps(row[field], ensure_ascii=False)
            valid.append(row)
            entry.update(duration_s=len(audio) / rate, source_duration_s=info.duration,
                         sample_rate=info.samplerate, channels=info.channels, sha256=digest)
        except (ValueError, RuntimeError, OSError) as exc:
            entry.update(status="excluded", error=str(exc))
            exclusions.append({"track_id": track_id, "error": str(exc)})
        inventory.append(entry)
        if index % 500 == 0:
            print(f"Validated {index}/8000: {len(valid)} usable, {len(exclusions)} excluded", flush=True)
    if not valid:
        raise ValueError("No playable licensed tracks; the manifest was not published.")
    # Preserve every source row, including failed audio and missing licences.
    fields = list(dict.fromkeys(field for entry in inventory for field in entry))
    with (root / "inventory.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(inventory)
    temporary = root / "metadata.csv.tmp"
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(Track.__dataclass_fields__))
        writer.writeheader()
        writer.writerows(valid)
    tracks = load_manifest(temporary)
    temporary.replace(root / "metadata.csv")
    result = {"dataset": "FMA Small", "downloaded_tracks": 8000, "usable_tracks": len(tracks),
              "excluded_tracks": len(exclusions), "exclusions": exclusions,
              "genre_counts": dict(Counter(entry["genre_top"] for entry in inventory if entry["status"] == "valid")),
              "manifest_sha256": manifest_fingerprint(tracks), "archive_sha1": report["archive_sha1"],
              "metadata_sha256": {name: file_hash(root / "source" / name) for name in ("tracks.csv", "genres.csv")},
              "decoder": {"soundfile": sf.__version__, "libsndfile": sf.__libsndfile_version__},
              "audio_storage": "original MP3, source sample rate/channels, no duplicate WAVs",
              "excerpt": "first up to 30 seconds of the supplied 30-second source clips",
              "unsupported_tags": ["instrument", "mood"]}
    (root / "preparation_report.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT / "data" / "fma_small")
    prepare(parser.parse_args().data_root)
