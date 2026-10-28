from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_all_modules_import_without_optional_models_or_cloud_clients():
    code = """
import importlib, pathlib, sys
for path in pathlib.Path('src').rglob('*.py'):
    parts = list(path.with_suffix('').parts)
    if parts[-1] == '__init__': parts.pop()
    importlib.import_module('.'.join(parts))
from src.core.config import settings
from src.vector.connection import vector_database
from src.jobs.job_execution import job_execution_store
assert not vector_database.connected
assert job_execution_store._pool is None
assert not settings.debug
heavy = ('torch', 'transformers', 'faster_whisper', 'sentence_transformers',
         'pyannote', 'google.cloud')
for name in heavy:
    assert name not in sys.modules, name
"""
    result = subprocess.run(  # noqa: S603 - fixed interpreter and source code
        [sys.executable, "-c", code],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "DEBUG": "release", "MEETING_AI_DEBUG": "false"},
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr
