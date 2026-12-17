"""Use Streamlit's bundled, offline fonts in raster thumbnails too."""
from functools import lru_cache
from pathlib import Path
import os
import streamlit
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1] / '.cache/display-fonts'


@lru_cache(maxsize=2)
def font_path(serif=False):
    """Convert the installed webfont once; no remote font requests or vendored binaries."""
    family = 'SourceSerifVariable-Roman' if serif else 'SourceSansVF-Upright'
    source = next((Path(streamlit.__file__).parent / 'static/static/media').glob(family + '*.woff2'))
    weight = 450 if serif else 400
    target = ROOT / (family + f'-{weight}.ttf')
    ROOT.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        font = TTFont(source)
        axes = {axis.axisTag: weight if axis.axisTag=='wght' else axis.defaultValue for axis in font['fvar'].axes}
        instantiateVariableFont(font, axes, inplace=True)
        font.flavor = None
        temporary = target.with_suffix(f'.{os.getpid()}.tmp')
        font.save(temporary)
        temporary.replace(target)
    return target


@lru_cache(maxsize=64)
def display_font(size, serif=False):
    return ImageFont.truetype(str(font_path(serif)), size)
