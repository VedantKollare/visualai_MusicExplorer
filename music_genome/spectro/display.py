"""Display-only rendering: spectrogram tiles and the enlarged plot with real axes.

Colour maps live here only. Descriptors never see these images.
"""
import textwrap
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from ..grid import TILE, font
from . import transforms

SPECTRUM_BOX = (8, 30, TILE - 8, 30 + (TILE - 16) // 2)  # 2:1 letterbox for the 128x256 image


@lru_cache(maxsize=1)
def colour_table():
    """Fixed 256-entry magma table so every tile shares one colour scale."""
    try:
        from matplotlib import colormaps
        return (colormaps["magma"](np.linspace(0, 1, 256))[:, :3] * 255).astype(np.uint8)
    except ImportError:
        grey = np.arange(256, dtype=np.uint8)
        return np.stack([grey] * 3, axis=1)


def colourise(image):
    """uint8 feature image (row 0 = low frequency) -> RGB with low frequencies at the bottom."""
    return Image.fromarray(colour_table()[np.flipud(np.asarray(image))])


def spectrogram_card(track, image, transform, rank=None, score=None, selected=False,
                     highlighted=False, tile_controls=False):
    """Square tile whose picture is the track's own spectrogram."""
    card = Image.new("RGB", (TILE, TILE), "#1c2b3d")
    draw = ImageDraw.Draw(card)
    left, top, right, bottom = SPECTRUM_BOX
    if image is None:
        draw.rectangle(SPECTRUM_BOX, fill="#101824")
        draw.text(((left + right) // 2, (top + bottom) // 2), "Spectrogram unavailable",
                  font=font(11), fill="#ffbdad", anchor="mm")
    else:
        card.paste(colourise(image).resize((right - left, bottom - top), Image.Resampling.BILINEAR), (left, top))
    colour = "#71e2c0" if selected else "#e5b66a" if highlighted else "#34465d"
    draw.rounded_rectangle((1, 1, TILE - 2, TILE - 2), radius=12, outline=colour, width=3)
    draw.text((12, 10), f"{track.track_id} · {transforms.LABELS[transform]}", font=font(11), fill="#71e2c0")
    title = textwrap.wrap(track.label, width=24)[:1] or [""]
    draw.text((12, bottom + 8), title[0], font=font(14), fill="#ffffff")
    draw.text((12, bottom + 28), (track.artist or "Artist unavailable")[:28], font=font(11), fill="#c0cede")
    if not tile_controls:
        footer = ", ".join(track.genre_tags or ()) or "Genre unavailable"
        if rank is not None:
            footer = f"#{rank}  {score:.3f}  ·  {footer}"
        draw.text((12, TILE - 22), footer[:34], font=font(11), fill="#e5b66a")
    return card


def card_renderer(transform, images):
    """Adapter with the shared render_grid card signature."""
    def render(track, rank=None, score=None, selected=False, highlighted=False, tile_controls=False):
        image = images.get(track.track_id, (None, None))[0]
        return spectrogram_card(track, image, transform, rank, score, selected, highlighted, tile_controls)
    return render


def detail_figure(path, transform, title=""):
    """Full-resolution transform with time/frequency axes, colour bar and valid duration."""
    import librosa.display
    from matplotlib.figure import Figure
    audio, valid_s = transforms.load_waveform(path)
    unit = transforms.native_transform(audio, transform)
    db = (unit - 1.0) * transforms.TOP_DB
    figure = Figure(figsize=(7, 3.2), layout="constrained")
    axis = figure.subplots()
    common = {"sr": transforms.SAMPLE_RATE, "hop_length": transforms.HOP, "x_axis": "time", "ax": axis,
              "cmap": "magma", "vmin": -transforms.TOP_DB, "vmax": 0}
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
    return figure, valid_s


def figure_image(figure, dpi=110):
    """Rasterise a Matplotlib figure for interfaces that show PIL images."""
    import io
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=dpi)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")
