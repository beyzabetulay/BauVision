"""Synthetic evidence fixtures, with no external OCR tool required."""
from dataclasses import replace
from pathlib import Path
import pytest
from baufortschritt.core.config import load_camera_profile, TimestampRegion
from baufortschritt.core.ocr_config import FieldStrategies
from baufortschritt.ingestion.frames import FrameData, DecodedFrame, FrameProvenance
from baufortschritt.ingestion.models import ContentFingerprint
from baufortschritt.timestamps.models import OcrResponse
from baufortschritt.timestamps.recognition import TimestampRecognizer
from baufortschritt.timestamps.validation.contracts import ExpectedSource
from baufortschritt.timestamps.validation.engine import TimestampValidator
from baufortschritt.timestamps.validation.policy import ValidationPolicy


@pytest.fixture
def validation_fixture(repository_root):
    profile=load_camera_profile(repository_root/'configs/profiles/synthetic-ocr.toml')
    strategies=tuple(replace(s,name='weekday-'+str(i),whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ') for i,s in enumerate(profile.recognition.fields[1].strategies))
    profile=replace(profile,weekday_region=TimestampRegion(0,0,80,40),recognition=replace(profile.recognition,fields=profile.recognition.fields+(FieldStrategies('weekday',strategies),)))
    frame=DecodedFrame(FrameProvenance('synthetic-source',ContentFingerprint('a'*64,1),profile.project_id,profile.camera_id,0,1),FrameData(320,60,bytes([255])*320*60*3),None)
    class Backend:
        def __init__(self):
            self.values={'date-gray':'2026-05-08','date-clahe':'2026-05-08','hour-psm8':'12','hour-psm13':'12','weekday-0':'FRI','weekday-1':'FRI'}
            self.calls=[]
        def recognize(self,image,strategy,limits,token):
            self.calls.append(strategy.name)
            return OcrResponse(self.values[strategy.name],'synthetic TSV',(),'fixture-1','synthetic')
    backend=Backend()
    recognizer=TimestampRecognizer(backend)
    def evidence(): return recognizer.recognize(frame,profile)
    def validator(policy=None): return TimestampValidator(profile,policy or ValidationPolicy(),ExpectedSource(frame.provenance))
    return profile,frame,backend,evidence,validator
