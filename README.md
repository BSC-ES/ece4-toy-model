# EC-Earth 4 ToyModel

The ToyModel emulates EC-Earth 4 performance metrics to test AutoLB's direct
ScriptEngine workflow without running EC-Earth, MPI, or OASIS.

## How it works

Predefined fictitious scaling curves in [`curves/`](curves/) drive the virtual
execution of OpenIFS and NEMO. The ToyModel generates NetCDF timelines, which
Lucia Lite can inspect to compute SYPD, CHSY, and coupling cost. These metrics
are synthetic, not measurements of real model or HPC performance.

AutoLB treats the model as a black box: it uses the same ScriptEngine workflow
and Lucia Lite processing as for a real model. The ToyModel writes an
`autolb-provenance.json` file so AutoLB versions with provenance support can
label the results as synthetic without changing how they run the model.

OpenIFS uses `COMP1` and NEMO uses `COMP2` by default. To choose another curve
(`COMP1`–`COMP4`), set `toy.oifs_curve` or `toy.nemo_curve` in the ScriptEngine platform YAML.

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

[Install AutoLB](https://auto-load-balance.readthedocs.io/en/latest/user-guide.html#install-autolb)
and activate its environment. Run the commands below from the AutoLB checkout.
Find `measurements.csv` and `final_report.pdf` under `state/` inside the chosen
output directory (for example, `local-study/state/`).

### Local

Use [AutoLB `main`](https://github.com/BSC-ES/auto-load-balance) at commit
`cd43bc6` or later. Copy
`config/ece4-toy-model-local.yml` from this repository and set `project_root` and
`conda_prefix` to the absolute paths of this checkout and the model environment.
The profile uses virtual nodes and ranks; it does not reserve physical cores.

```sh
autolb run --case ece4-scriptengine --config /path/to/ece4-toy-model-local.yml --output-dir ./local-study
```

### Remote HPC (Slurm)

Place this repository on the HPC host. Copy
`config/ece4-toy-model-remote.yml` to the AutoLB host and set the SSH host, remote `project_root` and `conda_prefix`, and
Slurm account, QoS, and partition. Each Slurm job requests one node and one CPU;
model nodes and ranks are virtual.

```sh
autolb run --case ece4-scriptengine --config /path/to/ece4-toy-model-remote.yml --output-dir ./remote-study
```

## Tests

```sh
LUCIA_SCRIPT=/path/to/lucia_lite_v2.py SCRIPTENGINE_SE=~/toy-env/bin/se python -m pytest tests
```

## License

The ToyModel is licensed under the [GNU General Public License, version 3](LICENSE).
