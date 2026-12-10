"""FR-EVT-001/009, NFR-MNT/EXT: offline CLI and framework dependency boundaries."""

import ast
import os
import subprocess
import sys

import pytest

pytestmark = pytest.mark.integration


def test_events_import_without_application_or_native_stacks(repository_root, tmp_path):
    script = '''
import importlib.abc
import sys
class Guard(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'fastapi','sqlalchemy','backend','frontend','experiments','cv2','numpy','PIL','av'}:
            raise RuntimeError('Forbidden dependency')
sys.meta_path.insert(0, Guard())
sys.path.insert(0, sys.argv[1])
from baufortschritt.events.models import ObservationTime
from baufortschritt.events.detectors.crane import CraneConfig
from baufortschritt.events.temporal import infer_events
assert ObservationTime('Europe/Berlin','2030-01-01',origin='reviewed_mapping',review_reference='synthetic').precision == 'day'
assert len(CraneConfig().sha256) == 64
'''
    result = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(repository_root/'src')],
                            cwd=tmp_path, capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr


def test_no_experiments_truth_labels_or_application_dependencies_in_runtime(repository_root):
    forbidden = {'fastapi', 'sqlalchemy', 'backend', 'frontend', 'experiments'}
    for path in (repository_root/'src/baufortschritt/events').rglob('*.py'):
        parsed = ast.parse(path.read_text())
        for node in ast.walk(parsed):
            imports = [n.name for n in node.names] if isinstance(node, ast.Import) else [node.module or ''] if isinstance(node, ast.ImportFrom) else []
            assert not any(name.split('.')[0] in forbidden for name in imports), path.name
            if path.name != 'cli.py':
                assert not any('benchmark' in name or 'evaluation' in name for name in imports), path.name


def test_synthetic_cli_full_archive_pipeline_and_second_process_restart(repository_root, tmp_path):
    output = tmp_path/'demo'
    env = dict(os.environ, PYTHONPATH=str(repository_root/'src'))
    result = subprocess.run([sys.executable, '-m', 'baufortschritt.events.cli', 'demo', '--output', str(output)],
                            cwd=repository_root, env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and '"events": 1' in result.stdout, result.stderr
    script = '''
from pathlib import Path
import sys
from baufortschritt.events.storage import ResultStore
run = ResultStore(Path(sys.argv[1])).load('synthetic-demo')
assert len(run['events']) == 1
assert run['events'][0]['verification_status'] == 'review_required'
assert run['daily'][0]['absent_count'] == 1
assert run['observations'][0]['time']['hour'] is None
'''
    result = subprocess.run([sys.executable, '-c', script, str(output/'results')], cwd=repository_root,
                            env=env, capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stderr
