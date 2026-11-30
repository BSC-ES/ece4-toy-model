"""Run the synthetic model from an AutoLB ScriptEngine allocation overlay."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import yaml

if __package__:
    from .timeline import interpolate_curve, write_timelines
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from toy_ecearth.timeline import interpolate_curve, write_timelines


def run(allocation: Path, run_dir: Path, oifs_curve: int = 1, nemo_curve: int = 2) -> None:
    payload = yaml.safe_load(allocation.read_text(encoding="utf8"))
    context = payload[0]["base.context"]
    groups = context["job"]["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("allocation must contain a nonempty job.groups list")
    ranks = {name: 0 for name in ("oifs", "nemo")}
    for group in groups:
        nodes = group.get("nodes")
        if not isinstance(nodes, int) or nodes <= 0:
            raise ValueError("group nodes must be a positive integer")
        for name in ranks:
            count = group.get(name, 0)
            if not isinstance(count, int) or count < 0:
                raise ValueError(f"invalid {name} group count")
            ranks[name] += nodes * count
    threads = context["job"]["oifs"]["omp_num_threads"]
    if not isinstance(threads, int) or threads <= 0:
        raise ValueError("OpenIFS threads must be a positive integer")
    curves = Path(__file__).resolve().parents[1] / "curves"
    files = {"OpenIFS": curves / f"COMP{oifs_curve}_scalability.csv",
             "oceanx": curves / f"COMP{nemo_curve}_scalability.csv"}
    lucia_ranks = {"OpenIFS": ranks["oifs"], "oceanx": ranks["nemo"]}
    speeds = {name: interpolate_curve(files[name], count) for name, count in lucia_ranks.items()}
    log = run_dir / "log" / "001"
    log.mkdir(parents=True, exist_ok=True)
    write_timelines(log, lucia_ranks, speeds)
    scenario = {
        "model": "ecearth4-toy-model",
        "timing": "virtual",
        "curve_files": {name: path.name for name, path in files.items()},
        "curve_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in files.items()},
        "generator_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (Path(__file__), Path(__file__).with_name("timeline.py"))
        },
        "steps": 190,
        "coupling_interval_seconds": 3600,
        "overhead_seconds": 0.01,
    }
    provenance = {
        "source": "synthetic",
        **scenario,
        "scenario_sha256": hashlib.sha256(json.dumps(scenario, sort_keys=True).encode()).hexdigest(),
        "ranks": ranks,
        "oifs_threads": threads,
        "sypd_curves": speeds,
        "allocation_sha256": hashlib.sha256(allocation.read_bytes()).hexdigest(),
    }
    (log / "autolb-provenance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf8")
    for name in ("timing.log", "load_balancing_info.txt"):
        (log / name).write_text("Synthetic virtual-time ToyModel; see autolb-provenance.json.\n", encoding="utf8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("allocation", type=Path)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--oifs-curve", type=int, choices=range(1, 5), default=1)
    parser.add_argument("--nemo-curve", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    run(args.allocation, args.run_dir, args.oifs_curve, args.nemo_curve)


if __name__ == "__main__":
    main()
