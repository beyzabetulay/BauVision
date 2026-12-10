"""Recognition evidence is not capture-time verification; no image dependencies."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum
from fractions import Fraction
import math

from baufortschritt.core.config import TimestampRegion
from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.core.ocr_config import OcrStrategy
from baufortschritt.ingestion.errors import ErrorCode
from baufortschritt.ingestion.frames import FrameProvenance
from baufortschritt.ingestion.models import CameraProfileReference
from baufortschritt.ingestion.progress import ProcessingState


class AttemptStatus(StrEnum):
    PARSED='parsed'
    EMPTY='empty'
    MALFORMED='malformed'
    ERROR='execution_failed'
    CANCELLED='cancelled'


class FieldStatus(StrEnum):
    CANDIDATES='unverified_candidates'
    CONFLICT='conflicting_candidates'
    EMPTY='empty'
    MALFORMED='malformed'
    ERROR='execution_failed'
    INCOMPLETE='incomplete'


@dataclass(frozen=True)
class GrayImage:
    width: int
    height: int
    pixels: bytes = field(repr=False)

    def __post_init__(self):
        if type(self.width) is not int or type(self.height) is not int or min(self.width,self.height)<1 or not isinstance(self.pixels,bytes) or len(self.pixels)!=self.width*self.height:
            raise ValueError('Invalid grayscale image')


@dataclass(frozen=True)
class OcrWord:
    text: str
    confidence: Decimal | None
    box: tuple[int,int,int,int]

    def __post_init__(self):
        if not isinstance(self.text,str) or not isinstance(self.box,tuple) or len(self.box)!=4 or any(type(n)is not int or n<0 for n in self.box):
            raise ValueError('Invalid OCR word')
        if self.confidence is not None and (not isinstance(self.confidence,Decimal) or not self.confidence.is_finite() or not 0<=self.confidence<=100):
            raise ValueError('Invalid OCR confidence')


@dataclass(frozen=True)
class OcrResponse:
    raw_text: str
    raw_tsv: str
    words: tuple[OcrWord,...]
    engine_version: str
    engine: str = 'tesseract'

    def __post_init__(self):
        if any(not isinstance(s,str) for s in (self.raw_text,self.raw_tsv,self.engine_version)) or not isinstance(self.words,tuple) or any(not isinstance(w,OcrWord) for w in self.words):
            raise ValueError('Invalid OCR response')
        validate_identifier(self.engine)


@dataclass(frozen=True)
class Candidate:
    field: str
    normalized_text: str
    value: date | int | str
    verified: bool = field(default=False,init=False)

    def __post_init__(self):
        if not isinstance(self.normalized_text,str) or not self.normalized_text:
            raise ValueError('Candidate text required')
        valid=(self.field=='date' and type(self.value)is date) or (self.field=='hour' and type(self.value)is int and 0<=self.value<=23) or (self.field=='weekday' and isinstance(self.value,str) and bool(self.value))
        if not valid: raise ValueError('Invalid candidate value')


@dataclass(frozen=True)
class RecognitionAttempt:
    field: str
    roi: TimestampRegion
    strategy: OcrStrategy
    status: AttemptStatus
    elapsed_seconds: float
    response: OcrResponse | None = None
    candidate: Candidate | None = None
    failure: ErrorCode | None = None
    engine: str | None = None
    engine_version: str | None = None

    def __post_init__(self):
        if self.field not in {'date','hour','weekday'} or not isinstance(self.roi,TimestampRegion) or not isinstance(self.strategy,OcrStrategy) or not isinstance(self.status,AttemptStatus):
            raise ValueError('Invalid recognition attempt')
        if isinstance(self.elapsed_seconds,bool) or not isinstance(self.elapsed_seconds,(int,float)) or not math.isfinite(self.elapsed_seconds) or self.elapsed_seconds<0: raise ValueError('Invalid attempt duration')
        if self.failure is not None and not isinstance(self.failure,ErrorCode): raise ValueError('Invalid attempt failure code')
        if (self.status==AttemptStatus.PARSED)!=(self.candidate is not None): raise ValueError('Inconsistent candidate attempt')
        if self.candidate is not None and self.candidate.field!=self.field: raise ValueError('Candidate field mismatch')
        if (self.status in {AttemptStatus.ERROR,AttemptStatus.CANCELLED}) != (self.failure is not None): raise ValueError('Inconsistent attempt failure')
        if self.status in {AttemptStatus.PARSED,AttemptStatus.EMPTY,AttemptStatus.MALFORMED} and not isinstance(self.response,OcrResponse): raise ValueError('Raw evidence required')
        if self.response is not None:
            object.__setattr__(self,'engine',self.response.engine)
            object.__setattr__(self,'engine_version',self.response.engine_version)
        if self.engine is not None: validate_identifier(self.engine)
        if self.engine_version is not None and (not isinstance(self.engine_version,str) or not 1<=len(self.engine_version)<=128 or any(ord(c)<32 for c in self.engine_version)):
            raise ValueError('Invalid OCR engine version')


@dataclass(frozen=True)
class FieldEvidence:
    field: str
    status: FieldStatus
    attempts: tuple[RecognitionAttempt,...]

    def __post_init__(self):
        if self.field not in {'date','hour','weekday'} or not isinstance(self.status,FieldStatus) or not isinstance(self.attempts,tuple) or any(not isinstance(a,RecognitionAttempt) or a.field!=self.field for a in self.attempts):
            raise ValueError('Invalid field evidence')
        values={a.candidate.value for a in self.attempts if a.candidate is not None}
        if self.status==FieldStatus.CONFLICT and len(values)<2: raise ValueError('Conflicting evidence requires distinct candidates')
        if self.status==FieldStatus.CANDIDATES and len(values)!=1: raise ValueError('Candidate evidence requires one distinct value')

    @property
    def candidates(self) -> tuple[Candidate,...]:
        # Preserve every attempt; this view deduplicates values, not the evidence.
        values={a.candidate.value:a.candidate for a in self.attempts if a.candidate is not None}
        return tuple(values.values())


@dataclass(frozen=True)
class FrameEvidence:
    provenance: FrameProvenance
    profile: CameraProfileReference
    pts: int | None
    time_base: Fraction | None
    state: ProcessingState
    fields: tuple[FieldEvidence,...]
    elapsed_seconds: float
    frame_width: int
    frame_height: int
    rotation_ccw_degrees: int
    failure: ErrorCode | None = None

    def __post_init__(self):
        if not isinstance(self.provenance,FrameProvenance) or not isinstance(self.profile,CameraProfileReference): raise ValueError('Invalid evidence provenance')
        if (self.provenance.project_id,self.provenance.camera_id)!=(self.profile.project_id,self.profile.camera_id): raise ValueError('Evidence association mismatch')
        if self.pts is not None and type(self.pts)is not int: raise ValueError('Invalid media PTS')
        if self.time_base is not None and (not isinstance(self.time_base,Fraction) or self.time_base<=0): raise ValueError('Invalid media time base')
        if not isinstance(self.state,ProcessingState) or self.state==ProcessingState.RUNNING or not isinstance(self.fields,tuple) or any(not isinstance(f,FieldEvidence) for f in self.fields): raise ValueError('Invalid evidence state')
        if isinstance(self.elapsed_seconds,bool) or not isinstance(self.elapsed_seconds,(int,float)) or self.elapsed_seconds<0 or not math.isfinite(self.elapsed_seconds): raise ValueError('Invalid recognition duration')
        if self.failure is not None and not isinstance(self.failure,ErrorCode): raise ValueError('Invalid recognition failure code')
        if (self.failure is not None)!=(self.state in {ProcessingState.FAILED,ProcessingState.CANCELLED}): raise ValueError('Inconsistent recognition failure')
        if self.state==ProcessingState.CANCELLED and self.failure!=ErrorCode.CANCELLED: raise ValueError('Invalid recognition cancellation')
        if len({f.field for f in self.fields})!=len(self.fields): raise ValueError('Duplicate evidence fields')
        if type(self.frame_width)is not int or type(self.frame_height)is not int or min(self.frame_width,self.frame_height)<1:
            raise ValueError('Invalid original frame dimensions')
        if type(self.rotation_ccw_degrees)is not int or not -180<=self.rotation_ccw_degrees<=180:
            raise ValueError('Invalid original rotation hint')
        if any(a.roi.x+a.roi.width>self.frame_width or a.roi.y+a.roi.height>self.frame_height for f in self.fields for a in f.attempts):
            raise ValueError('Evidence region exceeds original frame')
