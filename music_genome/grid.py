"""Shared square metadata cards, grid placement and click mapping."""
import math
import random
import textwrap
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .settings import LAYOUTS, ORDERS

TILE = 208
GAP = 8
PITCH = TILE + GAP
BACKGROUND = "#101a20"


def ordered_ids(ids, order="Original", seed=42, matches=None):
    """Change track order independently of where the grid places it."""
    if order not in ORDERS:
        raise ValueError(f"Unknown order: {order}")
    result = list(ids)
    if order == "Random":
        random.Random(int(seed)).shuffle(result)
    elif order == "Similarity":
        if matches is None:
            raise ValueError("Run a query before choosing Similarity order.")
        allowed = set(ids)
        result = [track_id for track_id, _ in matches if track_id in allowed]
    return result


def scanning_cells(count, columns=4, layout="Raster"):
    """Place a fixed sequence using the lecture's five traversals."""
    if columns < 1 or layout not in LAYOUTS:
        raise ValueError("Invalid columns or grid layout.")
    rows = math.ceil(count / columns)
    if count == 0:
        return []
    if layout == "Raster":
        return [(i // columns, i % columns) for i in range(count)]
    if layout == "Zigzag":
        return [(row, col) for row in range(rows)
                for col in (range(columns) if row % 2 == 0 else range(columns - 1, -1, -1))][:count]
    if layout.startswith("Spiral"):
        cells, top, bottom, left, right = [], 0, rows - 1, 0, columns - 1
        while top <= bottom and left <= right:
            cells.extend((top, col) for col in range(left, right + 1))
            top += 1
            cells.extend((row, right) for row in range(top, bottom + 1))
            right -= 1
            if top <= bottom:
                cells.extend((bottom, col) for col in range(right, left - 1, -1))
                bottom -= 1
            if left <= right:
                cells.extend((row, left) for row in range(bottom, top - 1, -1))
                left += 1
        return (cells[::-1] if layout == "Spiral outward" else cells)[:count]
    side = 1
    while side < max(rows, columns):
        side *= 2
    cells = []
    for distance in range(side * side):
        x = y = 0
        step, value = 1, distance
        while step < side:
            rx, ry = 1 & (value // 2), 1 & (value ^ (value // 2))
            if ry == 0:
                if rx == 1:
                    x, y = step - 1 - x, step - 1 - y
                x, y = y, x
            x, y = x + step * rx, y + step * ry
            value //= 4
            step *= 2
        if y < rows and x < columns:
            cells.append((y, x))
        if len(cells) == count:
            break
    return cells


@lru_cache(maxsize=32)
def font(size):
    """Prefer a system font with accented and multilingual track names."""
    for name in ("DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def metadata_card(track, rank=None, score=None, selected=False, highlighted=False, tile_controls=False, render_scale=1):
    """Draw text at native display resolution rather than enlarging a small bitmap."""
    scale = int(render_scale)
    size = TILE * scale
    image = Image.new('RGB', (size, size), '#1b2b32')
    draw = ImageDraw.Draw(image)
    def xy(box):
        return tuple(int(v * scale) for v in box)
    colour = '#a6d4b8' if selected else '#ddc49a' if highlighted else '#34484d'
    draw.rounded_rectangle(xy((1, 1, TILE-2, TILE-2)), radius=12*scale, outline=colour,
                           width=(2 if selected or highlighted else 1)*scale)
    draw.line(xy((14, 13, 42, 13)), fill='#a6d4b8', width=2*scale)
    title = textwrap.wrap(track.label, width=20)[:3]
    draw.multiline_text(xy((14, 23)), '\n'.join(title), font=font(16*scale), fill='#eeeae1', spacing=3*scale)
    draw.text(xy((14, 107)), (track.artist or 'Artist unavailable')[:25], font=font(12*scale), fill='#b5c4c2')
    tags = ', '.join((track.genre_tags or ()) + (track.instrument_tags or ()) + (track.mood_tags or ())) or 'Tags unavailable'
    draw.multiline_text(xy((14, 129)), '\n'.join(textwrap.wrap(tags, 28)[:2]), font=font(11*scale), fill='#b5c4c2')
    footer = f'{track.excerpt_duration_s:.0f}s excerpt'
    if rank is not None:
        footer += f'  |  #{rank}  {score:.3f}'
    if not tile_controls:
        draw.text(xy((14, 180)), footer, font=font(11*scale), fill='#ddc49a')
    return image


@dataclass
class GridPage:
    image: Image.Image
    cells: dict
    page: int
    pages: int
    total: int
    render_scale: int = 1

    def track_at(self, x, y):
        """Ignore gaps, empty cells and clicks outside the canvas."""
        x, y = x / self.render_scale, y / self.render_scale
        if x < GAP or y < GAP or x >= self.image.width / self.render_scale or y >= self.image.height / self.render_scale:
            return None
        col, row = int((x - GAP) // PITCH), int((y - GAP) // PITCH)
        if (x - GAP) % PITCH >= TILE or (y - GAP) % PITCH >= TILE:
            return None
        return self.cells.get((row, col))


def render_grid(tracks, ids, columns=4, layout="Raster", page=1, page_size=16,
                selected_id=None, matches=None, show_path=False, show_scores=True, tile_controls=False,
                card=None, render_scale=1):
    """All orderings and interfaces use this renderer and its click map.

    `card` lets a prong supply its own square tile (same signature as metadata_card).
    """
    card = card or metadata_card
    if render_scale not in (1, 2, 3):
        raise ValueError('Use display scale 1, 2 or 3.')
    if not 1 <= columns <= 8 or not 1 <= page_size <= 64:
        raise ValueError("Use 1–8 columns and 1–64 tracks per page.")
    pages = max(1, math.ceil(len(ids) / page_size))
    page = max(1, min(int(page), pages))
    visible = ids[(page - 1) * page_size:page * page_size]
    rows = max(1, math.ceil(len(visible) / columns))
    canvas = Image.new("RGB", ((columns * PITCH + GAP)*render_scale, (rows * PITCH + GAP)*render_scale), BACKGROUND)
    lookup = {track.track_id: track for track in tracks}
    ranks = {track_id: (i + 1, score) for i, (track_id, score) in enumerate(matches or [])}
    cells = {}
    for track_id, (row, col) in zip(visible, scanning_cells(len(visible), columns, layout)):
        rank_value, score = ranks.get(track_id, (None, None))
        options = {'render_scale': render_scale} if render_scale > 1 else {}
        tile = card(lookup[track_id], rank_value if show_scores else None, score,
                    track_id == selected_id, track_id in ranks, tile_controls=tile_controls, **options)
        canvas.paste(tile, ((GAP + col * PITCH)*render_scale, (GAP + row * PITCH)*render_scale))
        cells[row, col] = track_id
    if show_path and cells:
        # Trace the placement sequence in the cards' free space; keep hit testing unchanged.
        draw = ImageDraw.Draw(canvas)
        points = [((GAP + col * PITCH + TILE - 18)*render_scale, (GAP + row * PITCH + 88)*render_scale) for row, col in cells]
        if len(points) > 1:
            draw.line(points, fill="#ddc49a", width=2*render_scale)
        for index, (x, y) in enumerate(points, 1):
            draw.ellipse((x - 12*render_scale, y - 12*render_scale, x + 12*render_scale, y + 12*render_scale), fill="#101a20", outline="#ddc49a")
            draw.text((x, y), str(index), fill="#ffffff", font=font(10*render_scale), anchor="mm")
    if not visible:
        ImageDraw.Draw(canvas).text((20, 35), "No tracks match the metadata filter.", fill="white", font=font(16))
    return GridPage(canvas, cells, page, pages, len(ids), render_scale)

