# Common FMA catalog

FMA Small is the only supported project corpus. Run `python3 scripts/download_fma.py`, then `.venv/bin/python prepare_fma.py`. The verified official release contains 8,000 originals; the current manifest contains 7,988 playable, licensed clips. Five missing licences, six decoder failures and one silent excerpt remain documented in the complete inventory. Original audio is preserved.

See [reproducible download and preparation](FMA_DOWNLOAD.md) for release hashes, storage needs, all excluded IDs, decoder versions and manifest fingerprint. Default data and cache roots are `data/fma_small` and `cache/fma_small`. The earlier 32-song FMA pilot uses its own roots.

Source genre annotations are retained. Instrument and mood labels are unknown; no inferred labels are presented as source metadata. Stable IDs such as `fma_000002` join every representation, query, thumbnail and audio route. Metadata cards are square and generated on demand. The spectrogram explorer uses transform-specific spectrogram thumbnails.

The model adapters decode mono audio and resample consistently for their checkpoint, process deterministic windows, pool and normalise vectors. Both reference stores reject stale manifests and align by ID. Audio/licence details and source hashes remain in the manifest and reports. FMA metadata is CC BY 4.0; individual audio licences vary. [Official source and terms](https://github.com/mdeff/fma).
