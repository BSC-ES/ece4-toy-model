import json
import os
from pathlib import Path
import subprocess

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]


def test_local_scriptengine_produces_synthetic_traces(tmp_path):
    se = os.environ.get("SCRIPTENGINE_SE")
    if not se:
        pytest.skip("set SCRIPTENGINE_SE to the ScriptEngine executable")
    environment = {**os.environ, "PATH": str(Path(se).parent) + os.pathsep + os.environ["PATH"]}
    output = tmp_path / "output"
    context = {"experiment": {"base_dir": str(ROOT), "run_dir": str(output)},
               "job": {"groups": [{"nodes": 1, "oifs": 48, "nemo": 96}],
                       "oifs": {"omp_num_threads": 4}}}
    allocation = tmp_path / "autolb-allocation.yml"
    allocation.write_text(yaml.safe_dump([{"base.context": context}]))
    result = subprocess.run([
        se, "--nocolor", str(ROOT / "scripts/platforms/local.yml"), str(allocation),
        str(ROOT / "scripts/runtime/scriptlib/main.yml"),
    ], cwd=tmp_path, env=environment, text=True, capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr
    log = output / "log/001"
    assert (log / "timeline_OpenIFS.nc").is_file(), result.stdout + result.stderr
    assert (log / "timeline_oceanx.nc").is_file()
    provenance = json.loads((log / "autolb-provenance.json").read_text())
    assert provenance["source"] == "synthetic"
    assert provenance["ranks"] == {"oifs": 48, "nemo": 96}
    assert provenance["oifs_threads"] == 4
