"""Produce deterministic synthetic OASIS-like timelines for Lucia.

This module does not run component models or simulate real MPI communication.
"""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import xarray as xr


FLAGS = {
    "flag_values": "0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10",
    "flag_meanings": "UNDF PUT GET MAP OUT READ RST TRN PART ENDF TERM",
}


def interpolate_curve(path: Path, ranks: int) -> float:
    with path.open(newline="", encoding="utf8") as stream:
        rows = [(int(row["nproc"]), float(row["SYPD"])) for row in csv.DictReader(stream)]
    if not rows or any(n <= 0 or not np.isfinite(s) or s <= 0 for n, s in rows):
        raise ValueError(f"invalid performance curve: {path}")
    counts, speeds = zip(*rows)
    if any(a >= b for a, b in zip(counts, counts[1:])):
        raise ValueError(f"curve ranks must be strictly increasing: {path}")
    if ranks <= 0 or ranks > counts[-1]:
        raise ValueError(f"rank count {ranks} is outside curve range 1..{counts[-1]}: {path}")
    if ranks < counts[0]:
        return speeds[0] * ranks / counts[0]
    return float(np.interp(ranks, counts, speeds))


def write_timelines(output: Path, ranks: dict[str, int], speeds: dict[str, float],
                    steps: int = 190, interval: int = 3600, overhead: float = 0.01) -> None:
    """Write one trace per component; interval and virtual event times are seconds."""
    if set(ranks) != {"OpenIFS", "oceanx"} or set(speeds) != set(ranks):
        raise ValueError("OpenIFS and oceanx ranks and speeds are required")
    if steps < 3 or interval <= 0 or not np.isfinite(overhead) or overhead <= 0:
        raise ValueError("invalid timeline duration or overhead")
    if any(int(n) != n or n <= 0 for n in ranks.values()):
        raise ValueError("rank counts must be positive integers")
    if any(not np.isfinite(s) or s <= 0 for s in speeds.values()):
        raise ValueError("speeds must be positive and finite")
    output.mkdir(parents=True, exist_ok=True)
    useful = {name: interval / (365 * speed) for name, speed in speeds.items()}
    period = max(useful.values()) + overhead
    for component_id, name in enumerate(("OpenIFS", "oceanx"), start=1):
        t = np.arange(steps, dtype=np.float64) * period
        starts = np.column_stack((t, t + useful[name])).reshape(-1)
        stops = np.column_stack((t, t + period)).reshape(-1)
        nx = steps * 2
        ds = xr.Dataset(
            data_vars={
                "timer_strt": (("ny", "nx"), np.broadcast_to(starts, (ranks[name], nx))),
                "timer_stop": (("ny", "nx"), np.broadcast_to(stops, (ranks[name], nx))),
                "kind": (("nx",), np.tile([8, 2], steps), FLAGS),
                "field": (("nx",), np.tile([0, 1], steps)),
                "component": (("nx",), np.tile([0, 3 - component_id], steps)),
                "tsid": (("nx",), np.repeat(np.arange(steps, dtype=np.int32) * interval, 2)),
            },
            attrs={"component_id": component_id, "source": "synthetic virtual-time ToyModel"},
        )
        ds.to_netcdf(output / f"timeline_{name}.nc")
