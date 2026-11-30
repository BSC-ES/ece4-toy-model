# EC-Earth 4 ToyModel

A synthetic, concurrent virtual-time model for exercising AutoLB's EC-Earth 4
ScriptEngine workflow. It is not EC-Earth and does not run MPI or OASIS. The
results are synthetic; they cannot establish real model or HPC performance.

**Status:** the Fitter workflow has been exercised locally and through MN5
Slurm with real ScriptEngine and Lucia. The MN5 test used an earlier development
snapshot, before scenario fingerprinting was added. Local execution requires
an AutoLB version with local ScriptEngine support.

## Local quickstart

Use the AutoLB development version that supports ScriptEngine local execution.
Create an environment for the model and ScriptEngine, separate from AutoLB's
own environment:

```sh
python -m venv /path/to/toy-env
/path/to/toy-env/bin/pip install 'scriptengine==1.2.0' \
  scriptengine-tasks-hpc numpy xarray scipy pyyaml netCDF4
```

Copy `config/autolb-local.yml` and replace the absolute environment and project
paths. Then, from the AutoLB checkout:

```sh
python -m src.cli.run_ece4_scriptengine --case ece4-scriptengine \
  --config /path/to/autolb-local.yml --state /path/to/new-study.json \
  --poll-interval-seconds 1
```

The profile uses virtual nodes and ranks: no equivalent physical cores are
reserved. The model computes synthetic coupling events, and Lucia runs in the
AutoLB environment. The workflow generates `measurements.csv`, a final report
and diagnostics under the state directory. Provenance identifies synthetic
results; energy and EDP are not modelled.

## Remote Slurm

Place this project on the HPC, use an existing compatible ScriptEngine Python
environment on that host, and copy `config/autolb-slurm.yml` locally. Set the
SSH host, remote project and environment paths, Slurm account, QoS and
partition. Run the same AutoLB command with the remote profile. AutoLB performs
SSH, ScriptEngine submission, scheduler polling and local Lucia processing.

The virtual allocation is passed to the model, but each actual Slurm job
requests one node and one task with one CPU per task. Site policies can impose
a larger minimum allocation or exclusive nodes. The remote profile requires a
partition. Queue time and polling can dominate the short model runtime.

## Tests

```sh
LUCIA_SCRIPT=/path/to/lucia_lite_v2.py \
SCRIPTENGINE_SE=/path/to/toy-env/bin/se python -m pytest tests
```

## Curves and accounting

The illustrative curves are copied from the earlier ToyModel repository at
commit `741d0d68ca63a28249e9854de10108c4056cb79d`, with the user's permission.
The four `COMP1`–`COMP4` CSVs are unchanged. By default, OpenIFS uses `COMP1`
and NEMO uses `COMP2`. Set `toy.oifs_curve` and `toy.nemo_curve` to integers
from 1 to 4 in the ScriptEngine platform YAML to choose another pair.
Below 112 ranks, throughput scales linearly from the origin to the first CSV
point. Above 2800 ranks, the model rejects the allocation. These curves do not
describe real models.

At each coupling step the components execute concurrently. Their useful times
come from the curves; coupled elapsed time is the maximum useful time plus a
fixed virtual overhead. Each component waits for the rest of that interval.
The generated traces contain both endpoint steps. Lucia measures simulation
length between the first and last retained step IDs, so its component SYPD is
lower than the input curve by `(N-1)/N`, where `N` is the number of retained
steps. The default retains 130 steps; this endpoint effect is covered by tests.
The idealized timing assumptions and output provenance must not be interpreted
as actual OASIS behavior.
