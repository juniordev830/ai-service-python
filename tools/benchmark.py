"""Synthetic in-process report benchmark, no real text or network."""
from pathlib import Path
from statistics import median
from time import perf_counter
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.report import summarize_texts

for size in (1, 50, 100):
    batch = ["good bad ordinary " * 500] * size
    samples = []
    for _ in range(4):
        start = perf_counter()
        assert summarize_texts(batch)["analyzed"] == size
        samples.append((perf_counter() - start) * 1000)
    print(size, f"{median(samples[1:]):.3f} ms")
