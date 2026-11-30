import csv
import os
from pathlib import Path
import subprocess
import sys

import pytest

from toy_ecearth.timeline import interpolate_curve, write_timelines


ROOT = Path(__file__).resolve().parents[1]


def test_curve_interpolation_and_bounds():
    curve = ROOT / "curves" / "COMP1_scalability.csv"
    assert interpolate_curve(curve, 56) == 1.5
    assert interpolate_curve(curve, 112) == 3.0
    assert interpolate_curve(curve, 168) == pytest.approx(5.5)
    with pytest.raises(ValueError, match="outside curve range"):
        interpolate_curve(curve, 2801)
    with pytest.raises(ValueError, match="outside curve range"):
        interpolate_curve(curve, 0)


@pytest.mark.parametrize("ranks,speeds", [
    ({"OpenIFS": 0, "oceanx": 96}, {"OpenIFS": 3.23, "oceanx": 16.71}),
    ({"OpenIFS": 48, "oceanx": 96}, {"OpenIFS": 0, "oceanx": 16.71}),
    ({"OpenIFS": 48}, {"OpenIFS": 3.23}),
])
def test_invalid_allocations_and_speeds_fail(tmp_path, ranks, speeds):
    with pytest.raises(ValueError):
        write_timelines(tmp_path, ranks, speeds)


def test_lucia_real_mode(tmp_path):
    lucia = os.environ.get("LUCIA_SCRIPT")
    if not lucia:
        pytest.skip("set LUCIA_SCRIPT to lucia_lite_v2.py")
    ranks = {"OpenIFS": 48, "oceanx": 96}
    speeds = {"OpenIFS": 3.23, "oceanx": 16.71}
    write_timelines(tmp_path, ranks, speeds)
    result = subprocess.run([
        sys.executable, lucia, "--data_path", str(tmp_path), "average", "30", "30", "128",
        "--components_to_ignore", "RNFMAP", "--toy_model", "false",
        "--component-nthreads", "OpenIFS=4", "oceanx=1",
    ], capture_output=True, text=True, env={**os.environ, "MPLBACKEND": "Agg"})
    assert result.returncode == 0, result.stdout + result.stderr
    with (tmp_path / "lucia_lite_results" / "table.csv").open(newline="") as stream:
        rows = {row["component_name"]: row for row in csv.DictReader(stream)}
    assert set(rows) == {"OpenIFS", "oceanx", "Coupled"}
    assert [(int(rows[n]["nproc"]), int(rows[n]["nthreads"]), int(rows[n]["ncores"]))
            for n in ("OpenIFS", "oceanx")] == [(48, 4, 192), (96, 1, 96)]
    coupled = rows["Coupled"]
    assert int(coupled["ncores"]) == 288
    assert float(coupled["chsy"]) == pytest.approx(288 * 24 / float(coupled["sypd"]), rel=0.001)
    for name in ranks:
        row = rows[name]
        assert float(row["cpl_cost"]) == pytest.approx(
            100 * float(row["waiting_time"]) * int(row["ncores"]) /
            (float(coupled["exec_time"]) * 288), abs=0.002)
        # Lucia measures the interval between retained step IDs, while the
        # trace covers the complete first and last steps.
        assert float(row["sypd"]) == pytest.approx(speeds[name] * 129 / 130, abs=0.002)
