# EC-Earth 4 ToyModel

A synthetic, concurrent virtual-time model for exercising AutoLB's direct
ScriptEngine workflow. It does not run EC-Earth, MPI, or OASIS. Its results
do not measure real model or HPC performance.

## Quickstart

Install ScriptEngine in a Python environment on the host that runs the ToyModel:
your local machine for local runs, or the HPC host for Slurm runs.

```sh
python -m venv ~/toy-env
~/toy-env/bin/pip install 'scriptengine==1.2.0' scriptengine-tasks-hpc numpy xarray scipy pyyaml netCDF4
```

Set `scriptengine.conda_prefix` to the absolute path of `~/toy-env` on that host.
Despite the field name, a `venv` works; Conda is not required. Lucia runs in the
separate AutoLB environment.

Run the commands below from the AutoLB checkout with its environment active.
Each workflow writes `measurements.csv` and `final_report.pdf` in the directory
beside its state file (for example, `local-study/` for `local-study.json`).

### Local

Use an AutoLB version with local ScriptEngine support. Copy
`config/ecearth4-toy-model-local.yml` from this repository and set `project_root` and
`conda_prefix` to the absolute paths of this checkout and the model environment.
The profile uses virtual nodes and ranks; it does not reserve physical cores.

```sh
python -m src.cli.run_ece4_scriptengine --case ece4-scriptengine --config /path/to/ecearth4-toy-model-local.yml --state /path/to/local-study.json
```

### Remote HPC (Slurm)

Place this repository on the HPC host. Copy
`config/ecearth4-toy-model-remote.yml` to the AutoLB host and set the SSH host, remote `project_root` and `conda_prefix`, and
Slurm account, QoS, and partition. Each Slurm job requests one node and one CPU;
model nodes and ranks are virtual.

```sh
python -m src.cli.run_ece4_scriptengine --case ece4-scriptengine --config /path/to/ecearth4-toy-model-remote.yml --state /path/to/remote-study.json
```

## Curves and accounting

Predefine fictitious scaling curves as CSV files in [`curves/`](curves/).
OpenIFS uses `COMP1` and NEMO uses `COMP2` by default. To choose another curve
(`COMP1`–`COMP4`), set `toy.oifs_curve` or `toy.nemo_curve` in the ScriptEngine platform YAML.

## Tests

```sh
LUCIA_SCRIPT=/path/to/lucia_lite_v2.py SCRIPTENGINE_SE=~/toy-env/bin/se python -m pytest tests
```
