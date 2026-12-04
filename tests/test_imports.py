"""Smoke test: the Stage 1 packages that S3-M0 runs import in the declared environment.

S3-M0 T2. The packages are imported by their installed names (``fine_tuning``, not
``scripts.fine_tuning``), as the code itself imports them. Importing each package's ``cli``
module pulls in its third-party dependencies (transformers, peft, datasets, librosa, ...),
so a dependency missing from ``pyproject.toml`` fails here instead of at the start of a run.
No model is loaded and no audio is read.
"""

import importlib

import pytest

PACKAGES = ["baseline_eval", "dataset_versioning", "fine_tuning", "feedback_finetune"]


@pytest.mark.parametrize("package", PACKAGES)
def test_package_cli_imports(package: str) -> None:
    module = importlib.import_module(f"{package}.cli")
    # Every CLI package exposes main(); check it so a partial import does not pass.
    assert callable(module.main)
