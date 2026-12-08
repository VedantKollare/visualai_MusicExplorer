"""Run the complete FMA catalog through the existing extraction and UI pipeline."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from music_genome.runner import run

if __name__ == "__main__":
    run("fma_small")
