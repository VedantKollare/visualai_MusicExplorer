# Retrieval feature

Run `python extract_features.py --model CLAP` and separately `--model MERT`. Both use the same canonical excerpts, but separate sample rates, model adapters and cache files. A cache includes its track IDs and model/preprocessing provenance; loading it validates and aligns the rows.

All queries use `Explorer.retrieve`. Example queries use the cached vector and exclude the query track. Uploaded audio uses the same preprocessing and pooling as corpus audio. Text uses CLAP's aligned encoder; MERT has no text retrieval. All scores are cosine similarity between L2-normalised vectors.

The selected CLAP checkpoint is `laion/larger_clap_general`, trained on general audio, music and speech. The initial music-only HF conversion failed a real-data sanity check; see the README. Revisions are pinned. Run `python validate_local.py --models CLAP MERT` to check same-excerpt retrieval and distinct caption vectors. This verifies mechanics, not semantic retrieval accuracy.

