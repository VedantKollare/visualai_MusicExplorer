"""HOG and LBP descriptors computed on the uint8 feature image, never on a plot."""
import numpy as np

from ..similarity import normalise

HOG = {"orientations": 9, "pixels_per_cell": [16, 16], "cells_per_block": [2, 2], "block_norm": "L2-Hys",
       "input": "uint8 feature image / 255"}
LBP = {"P": 8, "R": 1, "method": "uniform", "bins": 10, "tiles": [4, 4],
       "pooling": "L1 histogram per tile, concatenated, then L2"}
DESCRIPTORS = ("hog", "lbp")
LABELS = {"hog": "HOG", "lbp": "LBP"}
CONFIG = {"hog": HOG, "lbp": LBP}


def hog_vector(image):
    """Oriented-gradient histogram: onsets are vertical edges, held notes horizontal."""
    from skimage.feature import hog
    return hog(image.astype(np.float32) / 255.0, orientations=HOG["orientations"],
               pixels_per_cell=tuple(HOG["pixels_per_cell"]), cells_per_block=tuple(HOG["cells_per_block"]),
               block_norm=HOG["block_norm"], feature_vector=True)


def lbp_vector(image):
    """Uniform LBP code histograms over a 4x4 grid of tiles (local texture by region)."""
    from skimage.feature import local_binary_pattern
    codes = local_binary_pattern(image, LBP["P"], LBP["R"], method=LBP["method"])
    rows, cols = LBP["tiles"]
    parts = []
    for band in np.array_split(codes, rows, axis=0):
        for tile in np.array_split(band, cols, axis=1):
            counts = np.bincount(tile.astype(np.int64).ravel(), minlength=LBP["bins"])[:LBP["bins"]]
            parts.append(counts / max(counts.sum(), 1))
    return np.concatenate(parts)


def describe(image, name):
    """Return a unit-length descriptor; zero-length vectors are rejected by normalise."""
    if image.dtype != np.uint8 or image.ndim != 2:
        raise ValueError("Descriptors need a 2D uint8 feature image.")
    vector = hog_vector(image) if name == "hog" else lbp_vector(image) if name == "lbp" else None
    if vector is None:
        raise ValueError(f"Unknown descriptor: {name}")
    return normalise(vector)
