"""Adapt FMA metadata to the shared catalog; keep retrieval dataset-independent."""
import ast
import csv
import random
from collections import defaultdict

BASE = "https://os.unil.cloud.switch.ch/fma/"
ARCHIVES = {"fma_metadata.zip": "f0df49ffe5f2a6008d7dc83c6915b31835dfe733",
            "fma_small.zip": "ade154f733639d52e35e32f5593efe5be76c6d70"}


def read_catalog(source, include_unlicensed=False):
    """Read the two FMA header rows without loading the whole table into memory."""
    with (source / "genres.csv").open(encoding="utf-8", newline="") as stream:
        genres = {int(row["genre_id"]): row["title"] for row in csv.DictReader(stream)}
    with (source / "tracks.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        keys = list(zip(next(reader), next(reader)))
        next(reader)  # The third header contains the index name.
        for row in reader:
            fields = dict(zip(keys, row))
            if fields[("set", "subset")] != "small":
                continue
            licence = fields[("track", "license")].strip()
            # Skip unspecified or unfamiliar licences instead of assuming permission.
            if not include_unlicensed and not licence.startswith(("Attribution", "Creative Commons Attribution", "CC0", "Public Domain")):
                continue
            track_id = f"{int(row[0]):06d}"
            tags = [fields[("track", "genre_top")]]
            tags += [genres[g] for g in ast.literal_eval(fields[("track", "genres_all")]) if g in genres]
            yield {"source_track_id": track_id, "title": fields[("track", "title")],
                   "artist": fields[("artist", "name")], "artist_id": fields[("artist", "id")],
                   "album": fields[("album", "title")], "licence": licence,
                   "genre_top": tags[0], "genre_tags": list(dict.fromkeys(tags)),
                   "member": f"fma_small/{track_id[:3]}/{track_id}.mp3"}


def pilot_candidates(rows, per_genre=4, seed=42):
    """Choose a balanced pilot with distinct artists in each genre, plus reserves."""
    if not 1 <= per_genre <= 6:
        raise ValueError("The pilot allows 1–6 songs per genre; full download needs confirmation.")
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["genre_top"]].append(row)
    if len(grouped) != 8:
        raise ValueError(f"Expected eight FMA Small genres, found {len(grouped)}.")
    rng = random.Random(seed)
    result = {}
    for genre, candidates in sorted(grouped.items()):
        candidates.sort(key=lambda row: row["source_track_id"])
        rng.shuffle(candidates)
        result[genre] = candidates
    return result
