from pathlib import Path
import pytest
from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion.frames import FrameData,DecodedFrame,FrameProvenance
from baufortschritt.ingestion.models import ContentFingerprint
from baufortschritt.timestamps.models import OcrResponse

@pytest.fixture
def ocr_profile(repository_root):
    return load_camera_profile(repository_root/'configs/profiles/synthetic-ocr.toml')

@pytest.fixture
def ocr_frame(ocr_profile):
    return DecodedFrame(FrameProvenance('synthetic-source',ContentFingerprint('a'*64,1),ocr_profile.project_id,ocr_profile.camera_id,0,1),
        FrameData(320,60,bytes([255])*320*60*3,pts=0),None)

class Backend:
    engine_name='synthetic'
    engine_version='synthetic-1'
    def __init__(self,results=None):
        self.results=results or {'date-gray':'2026-05-08','date-clahe':'2026-05-08','hour-psm8':'12','hour-psm13':'12'}
        self.calls=[]
    def recognize(self,image,strategy,limits,token):
        self.calls.append((image,strategy))
        value=self.results[strategy.name]
        if isinstance(value,Exception): raise value
        return OcrResponse(value,'synthetic raw TSV',(), 'synthetic-1',engine='synthetic')

@pytest.fixture
def backend(): return Backend()
