"""FR-VAL-001–008: no native/framework imports or ground-truth dependency."""
import ast
import subprocess
import sys
import pytest

pytestmark=pytest.mark.integration


def test_validation_import_without_native_or_application_stack(repository_root,tmp_path):
    script='''
import importlib.abc,sys
from pathlib import Path
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'cv2','numpy','av','fastapi','react','sqlalchemy','alembic','pytesseract','backend','frontend','experiments'}:
            raise RuntimeError('Forbidden dependency')
sys.meta_path.insert(0,Block())
sys.path.insert(0,sys.argv[1])
from baufortschritt.timestamps.validation import *
from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion.frames import FrameProvenance
from baufortschritt.ingestion.models import ContentFingerprint
profile=load_camera_profile(Path(sys.argv[2]))
policy=load_validation_policy(Path(sys.argv[3]))
source=ExpectedSource(FrameProvenance('synthetic-source',ContentFingerprint('a'*64,1),profile.project_id,profile.camera_id,0,1))
TimestampValidator(profile,policy,source)
assert 'baufortschritt.timestamps.validation.evaluation' not in sys.modules
assert 'baufortschritt.timestamps.benchmark' not in sys.modules
'''
    result=subprocess.run([sys.executable,'-I','-B','-c',script,str(repository_root/'src'),str(repository_root/'configs/profiles/synthetic-ocr.toml'),str(repository_root/'configs/profiles/synthetic-validation.toml')],cwd=tmp_path,capture_output=True,text=True,timeout=10)
    assert result.returncode==0,result.stderr


def test_runtime_never_imports_benchmark_or_evaluation(repository_root):
    root=repository_root/'src/baufortschritt/timestamps/validation'
    for path in root.glob('*.py'):
        if path.name=='evaluation.py': continue
        for node in ast.walk(ast.parse(path.read_text())):
            names=[]
            if isinstance(node,ast.Import): names=[alias.name for alias in node.names]
            elif isinstance(node,ast.ImportFrom): names=[node.module or '']
            assert all(not name.endswith(('.benchmark','.evaluation')) for name in names),path.name
