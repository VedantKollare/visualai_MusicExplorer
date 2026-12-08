"""Save a real-data comparison using the same renderer as the interfaces."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.explorer import Explorer, initial_state
from music_genome.grid import BACKGROUND, font
from music_genome.settings import ROOT


def render_preview():
    explorer = Explorer()
    state = {**initial_state(), "query": {"kind": "example", "value": explorer.ids[0]},
             "order": "Similarity", "page_size": 8, "compare": True,
             "compare_layout": "Spiral outward", "show_path": True}
    primary, comparison = explorer.build(state)[0], explorer.comparison(state)
    # Label the two actual grids; their track sequence and scores are identical.
    canvas = Image.new("RGB", (primary.image.width * 2 + 24, primary.image.height + 48), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    for index, (label, grid) in enumerate([("Raster", primary), ("Spiral outward", comparison)]):
        x = index * (primary.image.width + 24)
        draw.text((x + 10, 12), label, fill="white", font=font(20))
        canvas.paste(grid.image, (x, 48))
    path = ROOT / "docs" / "images" / "layout_comparison.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)
    print(path)


if __name__ == "__main__":
    render_preview()
