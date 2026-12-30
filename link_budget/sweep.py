"""Parameter sweeps: margin vs elevation angle and vs frequency.

Plots are generated only on demand to a caller-supplied path; nothing
is written by importing or running a sweep without an explicit path.
"""

import csv
from pathlib import Path

from .presets import Preset


def _linspace(start: float, stop: float, steps: int) -> list[float]:
    if steps < 2:
        raise ValueError("steps must be at least 2")
    step = (stop - start) / (steps - 1)
    return [start + i * step for i in range(steps)]


def margin_vs_elevation(preset: Preset, elevations_deg=None) -> list[dict]:
    """Link margin (and Eb/N0, slant range) across elevation angles."""
    elevations = elevations_deg if elevations_deg is not None \
        else _linspace(5.0, 90.0, 18)
    rows = []
    for el in elevations:
        result = preset.evaluate(elevation_deg=float(el))
        rows.append({
            "elevation_deg": float(el),
            "slant_range_km": result.slant_range_m / 1000.0,
            "fspl_db": result.fspl_db,
            "ebn0_db": result.ebn0_db,
            "margin_db": result.margin_db,
        })
    return rows


def margin_vs_frequency(preset: Preset, frequencies_hz=None) -> list[dict]:
    """Link margin across carrier frequencies, gains held fixed.

    Antenna gains are held at the preset values so the sweep isolates
    the frequency dependence of free-space path loss; a real retune
    would also change dish gain (G ~ f^2 for a fixed aperture).
    """
    if frequencies_hz is None:
        centre = preset.frequency_hz
        frequencies_hz = _linspace(0.5 * centre, 1.5 * centre, 11)
    rows = []
    for freq in frequencies_hz:
        result = preset.evaluate(frequency_hz=float(freq))
        rows.append({
            "frequency_ghz": float(freq) / 1e9,
            "fspl_db": result.fspl_db,
            "ebn0_db": result.ebn0_db,
            "margin_db": result.margin_db,
        })
    return rows


def write_csv(rows: list[dict], path: str | Path) -> Path:
    """Write sweep rows to a CSV file at the given path."""
    if not rows:
        raise ValueError("no rows to write")
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


def plot_sweep(rows: list[dict], x_key: str, y_key: str,
               path: str | Path, title: str = "") -> Path:
    """Plot one sweep series to an image file (matplotlib, on demand)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    xs = [row[x_key] for row in rows]
    ys = [row[y_key] for row in rows]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(xs, ys, marker="o")
    ax.axhline(0.0, color="grey", linewidth=0.8, linestyle="--")
    ax.set_xlabel(x_key)
    ax.set_ylabel(y_key)
    ax.set_title(title or f"{y_key} vs {x_key}")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = Path(path)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path
