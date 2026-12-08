# FMA Small pilot

The user requested the brief's 7.2 GiB alternative, with a pilot before approving a full download. This pilot contains 32 real FMA Small tracks, four from each of its eight top-level genres, selected with seed 42. After reviewing the pilot, the user approved the full 8,000-track download; see [the full download instructions](FMA_DOWNLOAD.md). This document records the earlier pilot evidence.

Source: [official FMA repository](https://github.com/mdeff/fma). FMA Small contains 8,000 thirty-second clips. The official audio ZIP is 7,679,594,875 bytes (7.15 GiB, advertised as 7.2 GiB). Its published full-archive SHA-1 is `ade154f733639d52e35e32f5593efe5be76c6d70`; this cannot be checked against a partial download. Metadata is CC BY 4.0; audio licences vary by track and are preserved verbatim. Audio and model caches remain local and gitignored.

## Preparation and storage

`prepare_fma_pilot.py` fetches the metadata ZIP directory and only `tracks.csv` and `genres.csv`. It reads the Small subset, skips absent/unrecognised licence descriptions, sorts source IDs, shuffles with a fixed seed and accepts four valid clips per top-level genre, with distinct artists within each genre. A failed clip is logged and the next seeded candidate is tried. There were **zero failures** in this run. Selection uses metadata rather than embeddings or retrieval results.

The audio archive is accessed with precise HTTP ranges. The reader requires HTTP 206 and the exact requested Content-Range, pins requests to the archive ETag, and refuses individual reads above 32 MiB. It never falls back to reading the whole archive. Each selected ZIP member passes the ZIP CRC check; each downloaded file receives a local SHA-256. These checks do not replace verifying the published full-archive checksum after a future full download. Completed members are CRC-checked and reused on reruns. A manifest is published only after the entire pilot validates.

The 32 MP3s total **31,996,213 bytes (32 MB)**. The retained source catalog tables take about 260 MB on disk; their initial compressed download was about 19.5 MB. No full audio or metadata ZIP was saved. Model weights were already present and are shared with the full FMA catalog. The two new embedding files total **154,516 bytes**.

Original thirty-second MP3s serve as the canonical clips. Their sample rates and channels are preserved. Corpus and query extraction use the existing mono/resampling adapter and the same pinned encoders. No duplicate PCM WAVs are needed. For the full collection, retaining extracted MP3s would take approximately the advertised archive size plus metadata, small embedding caches and the existing model weights; retaining the ZIP as well would add another 7.2 GiB.

The manifest is `data/fma_pilot/metadata.csv`, with `fma_` IDs, relative audio paths, actual titles/artists/albums, original genre labels, source identity, licences and hashes. Instrument/mood labels are unknown (`null`); Streamlit offers only the genre tag group. No mood or instrument labels are inferred. Some source genre labels cover speech or environmental recordings, so this is a functional development pilot rather than a retrieval-quality benchmark.

## Run and stop

From the project root:

```bash
.venv/bin/python scripts/fma_pilot.py serve
```

Open [the local FMA pilot](http://127.0.0.1:8502). Stop with Ctrl+C. If that terminal is unavailable, use `lsof -nP -iTCP:8502 -sTCP:LISTEN`, identify the process and run `kill -TERM <PID>`.

The runner sets `MUSIC_GENOME_DATA=data/fma_pilot`, `MUSIC_GENOME_CACHE=cache/fma_pilot` and offline model loading, then calls the existing entry points. There is no second FMA retrieval engine. Query state belongs to the Streamlit session; only the immutable catalog is cached globally.

## Measured checks

On this machine, CPU extraction for the 32 tracks took **15.88 seconds for CLAP** and **35.07 seconds for MERT**, including model loading. Sampled process RSS was approximately 859 MiB and 1,411 MiB respectively. CLAP vectors have 512 dimensions; MERT vectors have 768. Both stores carry track IDs, pinned revisions and manifest fingerprint `818e04190ab676f1fd4560a76552dfa5fc16a80ee20a80e37228e9ab5e6bcd38`.

Real-model validation passed for both spaces: finite unit vectors, library-query exclusion, identical audio-query top-1 at cosine 1.0 for first/middle/last tracks, separate text support for CLAP, nonconstant CLAP text results, and raster/Hilbert page alignment. This verifies implementation consistency, not semantic retrieval accuracy. Results are recorded locally in `cache/fma_pilot/validation.json` and model benchmark JSON files.

Chromium passed **16 checks**: twelve playback/UI checks covering the canvas, play/pause/resume, stop/rewind, reruns, song replacement, top query inputs, side similarity, comparison playback, keyboard controls and reset; plus actual description and library-song forms and MP3 upload/export through both CLAP and MERT. Each uploaded pilot clip returned its own ID first at cosine 1.0, with the selected model recorded in the exported CSV. The check waits for a model switch to finish before reading its updated export. There were no browser page errors. Evidence is in `cache/fma_pilot/tile_playback_validation.json` and [the screenshot](images/fma_pilot.png). Reproduce with `.venv/bin/python scripts/fma_pilot.py browser --queries` while the pilot server is running.

The automated suite passed **76 tests**, including range-download guards, repeatable pilot selection and unknown-label handling through manifest loading, filtering, rendering and export. Additional pilot review should judge listening quality and whether this corpus suits the intended exploration task before expanding.

The pilot preparation command still allows at most six tracks per genre. The approved full collection uses the separate `scripts/download_fma.py` and `prepare_fma.py` entry points and the same shared core pipeline.
