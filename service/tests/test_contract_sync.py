"""app/contract.py must be exactly what the generator makes from contract/openapi.yaml today.

If this fails, the contract changed without regenerating (or someone edited the
generated file). Fix: regenerate (`datamodel-codegen` from service/, options in
pyproject.toml), never hand-edit.
"""

import subprocess
import sys
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parents[1]
GENERATED = SERVICE_DIR / "app" / "contract.py"


def test_generated_models_match_contract(tmp_path):
    fresh = tmp_path / "contract.py"
    subprocess.run(
        [sys.executable, "-m", "datamodel_code_generator", "--output", str(fresh)],
        cwd=SERVICE_DIR,  # picks up [tool.datamodel-codegen] from pyproject.toml
        check=True,
        capture_output=True,
    )
    assert fresh.read_text() == GENERATED.read_text(), (
        "app/contract.py is stale: regenerate it from contract/openapi.yaml"
    )
