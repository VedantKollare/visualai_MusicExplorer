"""Download all FMA Small tracks and metadata with published checksum checks."""
import argparse
import json
import sys
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.downloads import download_archive
from music_genome.fma import ARCHIVES, BASE, read_catalog
from music_genome.settings import ROOT

def download(root, workers=None):
    """Keep archives, extract only needed entries, and record every original ID."""
    root = Path(root).resolve()
    source = root / "source"
    source.mkdir(parents=True, exist_ok=True)
    metadata = download_archive(BASE + "fma_metadata.zip", root / "archives" / "fma_metadata.zip",
                                ARCHIVES["fma_metadata.zip"], workers)
    with ZipFile(metadata) as archive:
        for name in ("tracks.csv", "genres.csv"):
            target = source / name
            temporary = target.with_suffix(".tmp")
            temporary.write_bytes(archive.read("fma_metadata/" + name))
            temporary.replace(target)
    catalog = sorted(read_catalog(source, include_unlicensed=True), key=lambda row: row["source_track_id"])
    if len(catalog) != 8000 or len({row["source_track_id"] for row in catalog}) != 8000:
        raise ValueError("Official metadata does not contain 8,000 unique Small IDs.")
    audio = download_archive(BASE + "fma_small.zip", root / "archives" / "fma_small.zip",
                             ARCHIVES["fma_small.zip"], workers)
    with ZipFile(audio) as archive:
        available = {info.filename for info in archive.infolist() if info.filename.endswith(".mp3")
                     and info.filename.startswith("fma_small/")}
        expected = {row["member"] for row in catalog}
        if available != expected:
            raise ValueError("Audio archive IDs differ from the official Small metadata.")
        for index, item in enumerate(catalog, 1):
            # Build paths from verified numeric IDs, never from untrusted ZIP paths.
            target = root / "audio" / (item["source_track_id"] + ".mp3")
            target.parent.mkdir(parents=True, exist_ok=True)
            data = archive.read(item["member"])  # Verifies ZIP member CRC.
            if not target.exists() or target.read_bytes() != data:
                temporary = target.with_suffix(".mp3.part")
                temporary.write_bytes(data)
                temporary.replace(target)
            if index % 500 == 0:
                print(f"Extracted and CRC-checked {index}/8000 MP3s", flush=True)
    report = {"dataset": "FMA Small", "downloaded_tracks": len(catalog),
              "source": "https://github.com/mdeff/fma", "archive_sha1": ARCHIVES,
              "verified": True, "audio_bytes": sum(p.stat().st_size for p in (root / "audio").glob("*.mp3")),
              "missing_licence_ids": ["fma_" + row["source_track_id"] for row in catalog if not row["licence"]],
              "track_ids": ["fma_" + row["source_track_id"] for row in catalog]}
    (root / "download_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"All 8,000 original tracks downloaded: {root}", flush=True)
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=ROOT / "data" / "fma_small")
    parser.add_argument("--workers", type=int, choices=range(1, 9),
                        help="Fresh download connections (default: 4); resumes reuse the saved count.")
    args = parser.parse_args()
    try:
        download(args.data_root, args.workers)
    except KeyboardInterrupt:
        print("Download stopped. Run the same command to resume saved progress.")
        raise SystemExit(130) from None
