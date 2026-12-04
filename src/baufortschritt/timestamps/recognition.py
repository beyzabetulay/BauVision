"""Independent field candidates; syntax or same-engine agreement is not validation."""

from dataclasses import dataclass
from datetime import datetime
import re
import time
from typing import Protocol

from baufortschritt.core.config import CameraProfile, ConfigurationError
from baufortschritt.core.ocr_config import OcrStrategy, RecognitionLimits
from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.frames import DecodedFrame
from baufortschritt.ingestion.models import CameraProfileReference
from baufortschritt.ingestion.progress import CancellationToken, ProcessingState
from baufortschritt.timestamps.models import (
    AttemptStatus, Candidate, FieldEvidence, FieldStatus, FrameEvidence, GrayImage,
    OcrResponse, RecognitionAttempt,
)
from baufortschritt.timestamps.preprocessing import preprocess
from baufortschritt.timestamps.roi import extract_grayscale
from baufortschritt.timestamps.tesseract import TesseractBackend


class OcrBackend(Protocol):
    def recognize(self,image:GrayImage,strategy:OcrStrategy,limits:RecognitionLimits,token:CancellationToken)->OcrResponse: ...


def parse_candidate(field: str, raw: str, profile: CameraProfile) -> Candidate | None:
    text=raw.strip()
    if field=='hour':
        if re.fullmatch(r'[0-9]{2}',text) and int(text)<=23: return Candidate(field,text,int(text))
    elif field=='date':
        template=profile.recognition.date_format
        pattern=''
        index=0
        while index<len(template):
            if template[index]=='%':
                index+=1
                pattern+= {'Y':r'[0-9]{4}','m':r'[0-9]{2}','d':r'[0-9]{2}','%':'%'}.get(template[index],'(?!)')
            else: pattern+=re.escape(template[index])
            index+=1
        if re.fullmatch(pattern,text):
            try: return Candidate(field,text,datetime.strptime(text,template).date())
            except ValueError: pass
    elif field=='weekday':
        for token in profile.recognition.weekday_tokens:
            if text.casefold()==token.casefold(): return Candidate(field,text,token)
    return None


def field_status(attempts, incomplete=False):
    if incomplete: return FieldStatus.INCOMPLETE
    values={a.candidate.value for a in attempts if a.candidate is not None}
    if len(values)>1: return FieldStatus.CONFLICT
    if values: return FieldStatus.CANDIDATES
    if any(a.status==AttemptStatus.MALFORMED for a in attempts): return FieldStatus.MALFORMED
    if any(a.status==AttemptStatus.EMPTY for a in attempts): return FieldStatus.EMPTY
    return FieldStatus.ERROR


class TimestampRecognizer:
    def __init__(self,backend:OcrBackend|None=None):
        self.backend=backend if backend is not None else TesseractBackend()

    def recognize(self,frame:DecodedFrame,profile:CameraProfile,*,cancellation:CancellationToken|None=None)->FrameEvidence:
        if profile.recognition is None: raise ConfigurationError('Recognition requires a schema-2 profile')
        if (frame.provenance.project_id,frame.provenance.camera_id)!=(profile.project_id,profile.camera_id):
            raise InventoryError(ErrorCode.INVALID_ASSOCIATION)
        reference=CameraProfileReference.from_profile(profile)
        started=time.monotonic()
        token=cancellation if cancellation is not None else CancellationToken()
        settings=profile.recognition
        fields=[]
        count=0
        def result(state,failure=None):
            return FrameEvidence(frame.provenance,reference,frame.image.pts,frame.image.time_base,state,tuple(fields),time.monotonic()-started,
                frame.image.width,frame.image.height,frame.image.rotation_ccw_degrees,failure)
        def check():
            if token.is_cancelled(): raise InventoryError(ErrorCode.CANCELLED)
            if time.monotonic()-started>settings.limits.frame_seconds or count>=settings.limits.max_attempts:
                raise InventoryError(ErrorCode.RESOURCE_LIMIT)
        try:
            if token.is_cancelled(): return result(ProcessingState.CANCELLED,ErrorCode.CANCELLED)
            profile.validate_for_image(frame.image.width,frame.image.height)
            for group in settings.fields:
                roi=getattr(profile,group.field+'_region')
                crop=extract_grayscale(frame,roi,max_pixels=settings.limits.max_roi_pixels)
                attempts=[]
                try:
                    for strategy in group.strategies:
                        check()
                        tick=time.monotonic()
                        count+=1
                        response=candidate=failure=None
                        try:
                            image=preprocess(crop,strategy.preprocessing,max_pixels=settings.limits.max_processed_pixels)
                            response=self.backend.recognize(image,strategy,settings.limits,token)
                            if not isinstance(response,OcrResponse): raise InventoryError(ErrorCode.OCR_MALFORMED)
                            candidate=parse_candidate(group.field,response.raw_text,profile)
                            status=AttemptStatus.PARSED if candidate else (AttemptStatus.EMPTY if not response.raw_text.strip() else AttemptStatus.MALFORMED)
                        except InventoryError as error:
                            failure=error.code
                            status=AttemptStatus.CANCELLED if failure==ErrorCode.CANCELLED else AttemptStatus.ERROR
                        attempts.append(RecognitionAttempt(group.field,roi,strategy,status,time.monotonic()-tick,response,candidate,failure,
                            getattr(self.backend,'engine_name',None),getattr(self.backend,'engine_version',None)))
                        if status==AttemptStatus.CANCELLED: raise InventoryError(ErrorCode.CANCELLED)
                        if token.is_cancelled(): raise InventoryError(ErrorCode.CANCELLED)
                        if time.monotonic()-started>settings.limits.frame_seconds: raise InventoryError(ErrorCode.RESOURCE_LIMIT)
                        # Always collect at least two attempts, including a plausible primary.
                        # Same-engine agreement supplies candidates only, never verification.
                        if settings.mode=='primary_fallback' and len(attempts)>=settings.minimum_attempts and all(a.status==AttemptStatus.PARSED for a in attempts) and len({a.candidate.value for a in attempts})==1:
                            break
                except InventoryError:
                    fields.append(FieldEvidence(group.field,FieldStatus.INCOMPLETE,tuple(attempts)))
                    raise
                fields.append(FieldEvidence(group.field,field_status(attempts),tuple(attempts)))
        except ConfigurationError: return result(ProcessingState.FAILED,ErrorCode.OCR_INPUT)
        except InventoryError as error:
            return result(ProcessingState.CANCELLED if error.code==ErrorCode.CANCELLED else ProcessingState.FAILED,error.code)
        failed=any(f.status==FieldStatus.ERROR for f in fields)
        return result(ProcessingState.FAILED if failed else ProcessingState.COMPLETED,ErrorCode.OCR_FAILED if failed else None)


@dataclass(frozen=True)
class RecognitionProgress:
    frames_processed:int=0
    attempts:int=0
    parsed:int=0
    empty:int=0
    malformed:int=0
    conflicting_fields:int=0
    execution_failures:int=0
    elapsed_seconds:float=0.0
    state:ProcessingState=ProcessingState.RUNNING


class RecognitionConsumer:
    """No result accumulation. Sink owns provisional evidence and its storage."""
    def __init__(self,recognizer,profile,sink,*,cancellation=None,on_progress=None):
        self.recognizer,self.profile,self.sink=recognizer,profile,sink
        self.token=cancellation if cancellation is not None else CancellationToken()
        self.on_progress=on_progress
        self.progress=RecognitionProgress()

    def __call__(self,frame):
        result=self.recognizer.recognize(frame,self.profile,cancellation=self.token)
        self.sink(result)
        attempts=[a for f in result.fields for a in f.attempts]
        old=self.progress
        self.progress=RecognitionProgress(old.frames_processed+1,old.attempts+len(attempts),
            old.parsed+sum(a.status==AttemptStatus.PARSED for a in attempts),old.empty+sum(a.status==AttemptStatus.EMPTY for a in attempts),
            old.malformed+sum(a.status==AttemptStatus.MALFORMED for a in attempts),old.conflicting_fields+sum(len(f.candidates)>1 for f in result.fields),
            old.execution_failures+sum(a.status==AttemptStatus.ERROR for a in attempts),old.elapsed_seconds+result.elapsed_seconds,
            ProcessingState.RUNNING if result.state==ProcessingState.COMPLETED else result.state)
        if self.on_progress is not None: self.on_progress(self.progress)
        if result.state==ProcessingState.CANCELLED:
            self.token.cancel()
            raise InventoryError(ErrorCode.CANCELLED)
        elif result.state==ProcessingState.FAILED: raise InventoryError(result.failure or ErrorCode.OCR_FAILED)
