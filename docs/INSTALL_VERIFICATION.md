# Installation verification — 24 December 2026

The documented runtime installation succeeded in a fresh Python 3.12.13 virtual environment on macOS Apple Silicon. The verification environment is ignored at `.cache/install-verification/` and does not use system site packages. The existing `.venv` was preserved.

## Commands verified

From the repository root, the check used the same runtime requirement file as the setup instructions:

```bash
python3.12 -m venv .cache/install-verification
.cache/install-verification/bin/python -m pip install -r requirements.txt
.cache/install-verification/bin/python -m pip check
.cache/install-verification/bin/python -m pytest -q
```

Pip used a project-local download cache and wrote resolution/install reports under `.cache/`; these options affect logging/download reuse, not the dependency requirements. All 154 distributions installed, including the `fonttools[woff]` extras. Package consistency passed.

| Check | Result |
| --- | --- |
| Fresh installation from PyPI | Passed |
| `pip check` | No broken requirements |
| Full automated suite | **187 passed, 1 skipped**, 5 warnings; 78 seconds |
| Native Python startup | HTTP startup passed on temporary port 18000 |
| Gradio startup | HTTP startup passed on temporary port 17860 |
| Streamlit startup | HTTP health passed on temporary port 18502 |
| Native/Gradio library queries | Rankings matched the shared controller across all **15** representations |
| Streamlit application rendering | Dataset, Spectrogram, Handcrafted and Foundation models rendered without application exceptions |
| Streamlit agreement rendering | All methods, Spectrogram methods and Handcrafted ablations rendered with 15/12/7 available methods respectively |
| Preparation/runner CLI loading | Download, preparation, extraction and FMA runner help commands loaded |
| Report build | Internal PDF compiled twice; 14 main pages + 1 reference page; no unresolved references or overfull boxes |

The one skipped test is the optional native Tk adapter check. Warnings concern platform core detection, library deprecations and a synthetic perturbation cast; they did not fail the suite. Temporary application process groups were stopped by the runtime check, without stopping the user's existing server.

## Selected resolved versions

| Package | Clean install |
| --- | --- |
| Python | 3.12.13 |
| NumPy | 2.5.5 |
| PyTorch | 2.16.0 |
| Transformers | 4.57.6 |
| Gradio | 5.50.0 |
| Streamlit | 1.69.0 |
| scikit-learn | 1.10.0 |
| UMAP | 0.6.1 |
| embedding-atlas | 0.20.0 |

`requirements.txt` specifies supported ranges, so this resolution differs from the older development snapshot in `requirements-lock.txt`. Projection cache identity includes exact dependency versions: reusing the bundle's original Atlas coordinates requires that snapshot, or recomputing maps with the installed versions. This is separate from query ranking and does not require downloading recordings in the audio-free workflow.

## Scope and retained evidence

During final README consolidation, **14 focused tests** covering archive download/resume behaviour, FMA preparation helpers and the portable database passed. Thirteen documented command-help checks passed, and all 140 local Markdown link targets existed. Both existing FMA archives passed their published SHA-1 checksums through `download_archive` with network access blocked; the downloader reused them without requests. The 8,000 source IDs, 7,988 playable rows and manifest fingerprint matched the preparation report. Archive and prepared-file sizes/modification times were unchanged. The existing SQLite bundle's `PRAGMA quick_check` returned `ok`, with all 15 representations present. These checks downloaded nothing, reran no full extraction and did not rebuild the database.

Runtime checks reused the existing recordings, manifest and feature caches. The FMA archives, pinned model downloads and full-corpus feature extraction were **not** repeated. Linux/Windows installations, GPU-specific execution and public access/video duration for the supplied links were not tested. The older exact snapshot was not installed into another new environment during this check.

Ignored evidence includes `.cache/clean-install.log`, `install-resolution.json`, `install-completed.json`, `clean-install-tests.log`, `install-runtime-results.json` and the three application logs. The runtime check used separate temporary ports and the public application APIs; Streamlit's testing API checked rendering. No Git commit or push was performed.
