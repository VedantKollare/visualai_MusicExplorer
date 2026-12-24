# Vedant: searching for music by its spectrogram

This is Vedant Kollare’s individual contribution guide for the Option B Sound Atlas project. The combined report was approved in class; this guide describes his contribution. [Approved combined report](docs/report/sound_atlas_report.pdf) · [Shared setup and installation verification](docs/SETUP.md).

- **Student:** Vedant Kollare, DATA434/COMP434 Visual AI, Krea University, December 2026
- **Report:** [Approved combined report (PDF)](docs/report/sound_atlas_report.pdf)
- **Showcase video (about 3 min):** [Watch on YouTube](https://youtu.be/mokrkRqBGIs)

I turn each song into a picture of its sound, describe the picture with ordinary image features, and use that to find similar songs. This is one of the three parts of Sound Atlas. The others are by [Tejas](README_TEJAS.md) and [Aryan](README_ARYAN.md).

![Spectrogram search in the app](docs/images/spectrogram_query.gif)

## What I found

- **Same song and same genre are different problems.** CQT + HOG found the original song at least 94% of the time after every edit I tried. LBP was better at genre but often failed on edited songs.
- **The descriptor can flip the result.** On the same Mel pictures, HOG scores 0.50 for Hip-Hop and PCA scores 0.10. Random is about 0.12. For Rock and Experimental, PCA is the best of the three.
- **Some songs show up in everyone's results.** One track was in the top ten of 404 other songs. The CSLS correction brought the largest count down to 126 without lowering genre precision.
- **Combining methods did not help.** CLAP alone scored 0.547. Joining all five sets of features scored 0.446.

![How often the original song is found after an edit](docs/images/spectro_analysis_robustness.png)

The findings above describe the original spectrogram studies, including the 200-song edit test. The combined report’s 250-song edit study is a separate later study.

Full results: [spectrogram study](docs/SPECTROGRAM_ANALYSIS.md) and [comparison of all three methods](docs/META_ANALYSIS.md).

## Dataset

FMA Small, from the [Free Music Archive dataset](https://github.com/mdeff/fma): 8,000 clips of up to 30 seconds in 8 genres. 7,988 are usable. My part covers 7,987, because `fma_072059` is almost silent. Metadata is CC BY 4.0 and each song has its own licence. The audio is not in this repository. See [how to download it](docs/FMA_DOWNLOAD.md).

## How it works

Each clip is converted to mono at 22.05 kHz and padded to 30 seconds. Clips with RMS below 1e-4 are rejected. Loudness is measured relative to the loudest point and limited to the range from 80 dB below it. The picture is resized to 128 x 256 and saved as whole numbers from 0 to 255. Three transforms are used: STFT, Mel and CQT.

| Descriptor | What it keeps | Numbers per song |
| --- | --- | ---: |
| HOG | Direction of edges | 3,780 |
| LBP | Local texture, on a 4 x 4 grid | 160 |
| Pixels | Average of each 4 x 4 block | 2,048 |
| PCA | Whole picture, compressed to keep 95% of the variation | STFT 743, Mel 1,882, CQT 1,803 |

**Similarity:** the app ranks songs by `2 x cosine - r`, where `r` is a song's average similarity to its own ten nearest songs (CSLS). The score shown on screen is the plain cosine. It is not a percentage.

**Grid:** original, random or similarity order, filled row by row, in a zigzag, in a spiral or along a Hilbert curve.

## Run it

The [main README's collapsible setup](README.md#setup-and-dataset) brings together Python 3.12 environment creation, dataset and SQLite downloads, all fifteen feature spaces, and Streamlit/Gradio/native Python launch commands. It also includes the optional commands for reproducing the original 200-song spectrogram study, meta-analysis and later ranking comparison. The [spectrogram study guide](docs/SPECTROGRAM_ANALYSIS.md) explains the protocols.

In Streamlit, open **Querying / Exploring** and choose **Spectrogram**. Compare original, random and similarity ordering, select a tile and inspect its metadata or neighbours. The SQLite route supports cached exploration without downloading recordings; playback and uploaded-audio queries require the full audio route.

The current 100-query ranking comparison is under **Analysis → Do representations complement each other?**, with All methods, Spectrogram methods and Handcrafted ablations subtabs. Its shared sample and protocols are described in [the ranking-agreement guide](docs/SONG_CORRELATION.md). It is separate from the older five-space meta-analysis.

## Individual contribution and collaboration

I led the spectrogram representation family: converting recordings into STFT, Mel and CQT pictures, extracting HOG/LBP descriptors, applying CSLS ranking correction and supporting visual queries. My original experiments compared genre retrieval, repeated-neighbour concentration and recovery after audio edits, including the 200-song edit study and the initial comparison across our three representation families.

With Aryan, I compared acoustic measurements with spectrogram patterns and interpreted edit-stability results. With Tejas, I worked on spectrogram descriptor extensions, query integration, ranking agreement and representation-combination experiments. Tejas added pooled-pixel/PCA descriptors, later shared interface integration and fusion extensions, and the separate 250-song edit study; Aryan led the handcrafted representation.

All three authors contributed to project selection, research questions and scope, shared interface design, cross-representation review, report discussion, figure review and showcase planning. These responsibilities follow the contribution table in Section 6.2 of the [report](docs/report/sound_atlas_report.pdf), including experimental design and interpretation alongside coding.

## AI and collaboration disclosure

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Claude (Anthropic) | Writing and debugging code, running the analysis, making figures, drafting the report and this README, writing the video script, editing the video and timing its subtitles. | The main precision scores were recomputed from the saved features and matched the earlier results. The automated tests pass. |

- **Collaborators:** Tejas Rao and Aryan. We shared the dataset, the app and the way of measuring results.
- **My individual contribution:** the STFT, Mel and CQT pictures, the HOG and LBP descriptors, the CSLS correction, the first spectrogram versions of the three apps, the edited-song test on 200 songs, and the comparison between our three methods.
- **Not mine:** the PCA and pixel descriptors, the later shared app work, the later fusion tests and the 250-song editing study are by Tejas. The measured features are by Aryan.

## Shared application AI assistance

| Tool | How it was used | What was checked or modified |
| --- | --- | --- |
| Coding agents (OpenAI Codex, Claude Code) | Assisted with implementation, debugging, interface refinements. | Code was checked with automated tests and interface checks; numerical claims were compared with saved measurements. |

For all agent-driven work, directions of the analysis, project scope and so on, were human decisions.
