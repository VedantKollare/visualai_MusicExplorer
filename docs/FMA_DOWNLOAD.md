# Shared FMA Small download

All collaborators should use the same official release and stable IDs. Run these commands from `visualai_MusicExplorer`. The downloader uses Python's standard library and does not download models, create WAV copies or require the UI packages.

```bash
python3 scripts/download_fma.py
```

This downloads `fma_small.zip` and `fma_metadata.zip`, verifies both published SHA-1 checksums, and extracts all **8,000 original MP3s** plus the two needed metadata tables. It compares the archive IDs with the official Small catalog and checks each extracted entry's ZIP CRC. The files remain local and gitignored. Do not share the audio through Git.

Press Ctrl+C to stop. Run the same command again to resume saved segments; it automatically reuses their saved worker count. Verified finished archives are reused. Four parallel segments are the default for a fresh download; use `--workers 1` through `--workers 8` to choose another count before starting. An explicit worker count must match an existing partial download. Use `--data-root /your/path/fma_small` to change the destination. Allow approximately **18 GB of free disk space** for archives, assembly and extracted MP3s, plus any model weights or feature caches you build later. Keeping the verified ZIP alongside the extracted MP3s uses about twice the audio archive size.

The default output is:

```text
data/fma_small/
  archives/fma_small.zip
  archives/fma_metadata.zip
  audio/000002.mp3, ...
  source/tracks.csv
  source/genres.csv
  download_report.json
```

Do not modify the original MP3s. Their sample rates and channels are preserved. IDs in the common manifest use the prefix `fma_`, followed by the six-digit source ID, such as `fma_000002`. Paths in manifests are relative to the dataset folder so the same catalog works on each collaborator's machine.

## Prepare the common manifest

Downloading is independent of decoding and feature extraction. For data preparation alone, use a Python 3.10+ virtual environment and the small data dependency file:

```bash
python3 -m venv .venv-data
.venv-data/bin/python -m pip install -r requirements-data.txt
.venv-data/bin/python prepare_fma.py
```

If the project's `.venv` already has its dependencies, simply run `.venv/bin/python prepare_fma.py`. Supply the same `--data-root` when using a custom download location. The script verifies the official archive checksums again, validates audio, and writes:

- `metadata.csv`: playable clips with a supplied track licence, in stable ID order.
- `inventory.csv`: all 8,000 source IDs, including excluded files and reasons.
- `preparation_report.json`: counts, exclusions, genre coverage and manifest fingerprint.

FMA's [documented errata](https://github.com/mdeff/fma/wiki) include empty and short clips. Short but decodable non-silent clips retain their actual duration. Empty, silent or undecodable files and rows without a supplied licence stay in the downloaded originals and inventory, and are excluded from the playable reference manifest. Thus **8,000 downloaded files does not promise 8,000 usable vectors**. Do not pad, replace or silently discard bad files. Different decoders may expose further failures; keep the report and compare stable IDs before sharing results.

Genre tags come from the source. Instrument and mood labels are unknown (`null`), and unsupported filters should be unavailable. Preserve titles, artists, albums and track-specific licence strings. FMA metadata is CC BY 4.0; audio is distributed under artist-selected licences. [Official FMA source and terms](https://github.com/mdeff/fma).

## Tejas features and UI

These steps require the full project dependencies and the two pinned model checkpoints in the shared local Hugging Face cache. The FMA runner uses offline model loading; downloading data does not acquire model weights.

```bash
.venv/bin/python scripts/fma.py extract --model CLAP
.venv/bin/python scripts/fma.py extract --model MERT
.venv/bin/python scripts/fma.py validate --models CLAP MERT
.venv/bin/python scripts/fma.py serve
```

CPU is the portable default. Use `--device mps` or `--device cuda` on supported hardware after checking it locally. `--window-batch-size 1` is the default; equal-length windows can be batched up to eight without padding MERT frames. Each completed track is checkpointed by audio identity and encoder configuration. An interrupted extraction resumes; `--rebuild` explicitly recomputes vectors. Failures are recorded in `cache/fma_small/extraction_failures.jsonl`, and a complete feature matrix is published only after all reference tracks succeed. No N-by-N similarity matrix is built for retrieval or full-corpus diagnostics.

Open [Streamlit on port 8502](http://127.0.0.1:8502). Stop the pilot server before starting the full catalog on that port. Stop with Ctrl+C; otherwise identify its PID with `lsof -nP -iTCP:8502 -sTCP:LISTEN` and run `kill -TERM <PID>`. Native and Gradio use the same corpus through `scripts/fma.py native` and `scripts/fma.py gradio`.

All collaborators must preserve the modular pipeline in [COLLABORATOR_NOTES.md](../COLLABORATOR_NOTES.md). Reuse the shared manifest, preprocessing, ranking, ordering, traversal, click map and playback functions. Each ordering method must use the same cohesive functions. Vedant's thumbnail must be the spectrogram itself; Tejas keeps square metadata tiles. Each student implements and submits their own prong.

## Official release identity

Source: [FMA repository](https://github.com/mdeff/fma).

| Archive | Published SHA-1 |
| --- | --- |
| `fma_small.zip` | `ade154f733639d52e35e32f5593efe5be76c6d70` |
| `fma_metadata.zip` | `f0df49ffe5f2a6008d7dc83c6915b31835dfe733` |

The Small audio archive is 7,679,594,875 bytes; metadata is 358,412,441 bytes. The local download report records the release, verified hashes, all source IDs and any missing licence metadata. Keep the report with your experiment configuration so all three prongs can agree on the same usable reference IDs.

## Completed local download

All **8,000 original MP3 files** were downloaded and CRC-checked after both archives passed their published checksums. Extracted MP3s total **7,975,016,002 bytes**. The canonical catalog contains **7,988 tracks** using SoundFile **0.14.0** and libsndfile **1.2.2**. The full inventory retains the remaining 12 source IDs and their reasons:

| IDs (with `fma_` prefix) | Reason |
| --- | --- |
| `003270`, `003271`, `003272`, `003273`, `003274` | Licence absent from the source metadata |
| `098565`, `098567`, `098569`, `099134`, `108925`, `133297` | Decoder could not produce a usable excerpt |
| `107535` | Silent decoded excerpt |

Some other files produce recoverable MPG123 frame warnings while returning usable finite audio. Validation checks the decoded excerpt rather than treating every decoder warning as a missing file. The raw source bytes remain unchanged.

The reference manifest fingerprint is `195e2ae143c5c002fb640159e4aa7c082b3eaf534344a17ebdce5e7bea472534`. Preparation also records SHA-256 hashes of the source metadata tables. Compare your usable ID set and decoder version with these results before comparing feature spaces; retain additional failures explicitly rather than inventing vectors or claiming identical coverage.

Both full reference caches have been built without extraction failures:

| Representation | Matrix | Device / windows per batch | Elapsed extraction | Cache bytes |
| --- | --- | --- | --- | --- |
| CLAP | 7,988 × 512 | CPU / 3 | 2,152.78 s | 15,189,793 |
| MERT | 7,988 × 768 | MPS / 1 | 1,875.47 s | 22,837,459 |

Extraction ran concurrently on this machine; these measurements include model loading and per-track checkpoint writes. They are not isolated hardware comparisons. Cache schema 2 records valid counts, dimensions, metric/direction, pinned revisions, exact preprocessing, dependency versions and manifest fingerprint. The two completed embedding files total 38,027,252 bytes. Additional per-track checkpoints allow recovery without repeating successful inference.

Real-data validation passed for both spaces: finite unit vectors, correct IDs, library-query exclusion, identical-excerpt top-1 retrieval at cosine 1.0 for the first/middle/last reference tracks, and raster/Hilbert alignment through the final page. CLAP text queries also passed. Example queries including cache loading took 0.054 s for CLAP and 0.079 s for MERT in this run. Diagnostic comparisons were bounded to 128 tracks, and no N-by-N matrix was built for the full corpus. Validation and benchmarks are saved in `cache/fma_small/`. These are implementation checks, not retrieval-quality findings.

An earlier foundation-only validation checkpoint passed **87 tests**. The latest full project run on 24 December 2026 passed **187 tests with one skip**; see [current validation scope](VALIDATION.md). Chromium passed **23 full-catalog checks**, including tile play/pause/resume/stop, keyboard playback, shared comparison playback, reset, description/library queries, and MP3 upload/result export in both model spaces. Query-reference playback was checked for both models and input sources, including persistence through filtering/layout changes and replacement by result playback. There were no browser page errors. The query-preview screenshot is [here](images/query_reference.png); the local browser report is `cache/fma_small/tile_playback_validation.json`. Reproduce with `.venv/bin/python scripts/fma.py browser --queries` while the full UI is running. The earlier pilot's data and evidence remain separate. The new tab shell and Atlas have separate integration checks; see [Atlas documentation](EMBEDDING_ATLAS.md).
