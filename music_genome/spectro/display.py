"""Display-only rendering: spectrogram tiles and the enlarged plot with real axes.

Colour maps live here only. Descriptors never see these images.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from ..grid import TILE
from ..display_fonts import font_path
from matplotlib.font_manager import FontProperties
from matplotlib.colors import LinearSegmentedColormap
from . import transforms

SPECTRUM_BOX = (0, 0, TILE, TILE)
# Cool low energy, sage structure and warm peak highlights; shared across recordings.
SPECTRAL_COLOURS = ['#101a20', '#213b48', '#436c79', '#65978c', '#a6d4b8', '#d5e5c8', '#ead1a4']


@lru_cache(maxsize=1)
def colour_table():
    """Fixed 256-entry sequential table so every tile shares one display scale."""
    colours = LinearSegmentedColormap.from_list('sound_atlas', SPECTRAL_COLOURS)
    return (colours(np.linspace(0, 1, 256))[:, :3] * 255).astype(np.uint8)


def colourise(image):
    """uint8 feature image (row 0 = low frequency) -> RGB with low frequencies at the bottom."""
    return Image.fromarray(colour_table()[np.flipud(np.asarray(image))])


def spectrogram_card(track, image, transform, rank=None, score=None, selected=False,
                     highlighted=False, tile_controls=False, render_scale=1):
    """Image-only square; the browser adds metadata and playback on hover."""
    if image is None:
        return Image.new("RGB", (TILE*render_scale, TILE*render_scale), "#101a20")
    return colourise(image).resize((TILE*render_scale, TILE*render_scale), Image.Resampling.LANCZOS)


def card_renderer(transform, images):
    """Adapter with the shared render_grid card signature."""
    def render(track, rank=None, score=None, selected=False, highlighted=False, tile_controls=False, render_scale=1):
        image = images.get(track.track_id, (None, None))[0]
        if render_scale > 1 and Path(track.audio_path).is_file():
            try:
                image = display_tensor(track.audio_path, Path(track.audio_path).stat().st_mtime_ns, transform)
            except (ValueError, OSError):
                pass
        return spectrogram_card(track, image, transform, rank, score, selected, highlighted, tile_controls, render_scale)
    return render


@lru_cache(maxsize=64)
def display_tensor(path, modified, transform):
    """Native-resolution display only; never write to descriptor caches."""
    audio, _ = transforms.load_waveform(path)
    tensor = transforms.native_transform(audio, transform)
    return np.rint(np.clip(tensor, 0, 1)*255).astype(np.uint8)


def detail_figure(path, transform, title=""):
    """Full-resolution transform with time/frequency axes, colour bar and valid duration."""
    import librosa.display
    from matplotlib.figure import Figure
    audio, valid_s = transforms.load_waveform(path)
    unit = transforms.native_transform(audio, transform)
    db = (unit - 1.0) * transforms.TOP_DB
    figure = Figure(figsize=(7, 3.2), layout="constrained", facecolor="#101a20")
    axis = figure.subplots()
    common = {"sr": transforms.SAMPLE_RATE, "hop_length": transforms.HOP, "x_axis": "time", "ax": axis,
              "cmap": LinearSegmentedColormap.from_list("sound_atlas", SPECTRAL_COLOURS), "vmin": -transforms.TOP_DB, "vmax": 0}
    if transform == "stft":
        mesh = librosa.display.specshow(db, y_axis="linear", **common)
    elif transform == "mel":
        mesh = librosa.display.specshow(db, y_axis="mel", fmax=transforms.SAMPLE_RATE // 2, **common)
    else:
        mesh = librosa.display.specshow(db, y_axis="cqt_hz", fmin=transforms.CQT_FMIN,
                                        bins_per_octave=transforms.CQT_BINS_PER_OCTAVE, **common)
    if valid_s < transforms.DURATION_S - 0.05:
        axis.axvline(valid_s, color="#71e2c0", linestyle="--", linewidth=1, label=f"valid audio ends {valid_s:.1f}s")
        axis.legend(loc="upper right", fontsize=7)
    axis.set_title(f"{transforms.LABELS[transform]} · {title}"[:80], fontsize=10)
    figure.colorbar(mesh, ax=axis, format="%+2.0f dB", label="peak-relative dB")
    for ax in figure.axes:
        ax.set_facecolor('#101a20')
        ax.tick_params(colors='#b5c4c2')
        for spine in ax.spines.values():
            spine.set_color('#34484d')
        for label in [*ax.get_xticklabels(), *ax.get_yticklabels(), ax.xaxis.label, ax.yaxis.label]:
            label.set_fontproperties(FontProperties(fname=font_path(), size=8))
            label.set_color('#b5c4c2')
    axis.title.set_fontproperties(FontProperties(fname=font_path(True), size=12))
    axis.title.set_color('#eeeae1')
    return figure, valid_s


def figure_image(figure, dpi=170):
    """Rasterise a Matplotlib figure for interfaces that show PIL images."""
    import io
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=dpi)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")
