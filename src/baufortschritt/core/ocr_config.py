"""Versioned OCR settings; no native, image or application dependencies."""

from dataclasses import dataclass
import math
import re

from baufortschritt.core.config import ConfigurationError, _integer, _validate_formats
from baufortschritt.core.identifiers import validate_identifier

METHODS = {'grayscale', 'cubic', 'clahe', 'adaptive_gaussian', 'blackhat'}


def _number(value, name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not minimum <= value <= maximum:
        raise ConfigurationError(f'Invalid numeric OCR setting: {name}')


@dataclass(frozen=True)
class Preprocessing:
    method: str = 'grayscale'
    scale: int = 1
    block_size: int = 31
    constant: float = 7.0
    clip_limit: float = 2.0
    tile_size: int = 8
    kernel_size: int = 5

    def __post_init__(self):
        if not isinstance(self.method,str) or self.method not in METHODS:
            raise ConfigurationError('Unsupported preprocessing method')
        _integer(self.scale, 'scale', 1, 8)
        for name, value in [('block_size',self.block_size),('kernel_size',self.kernel_size)]:
            _integer(value,name,3,255)
            if value % 2 == 0: raise ConfigurationError('OCR kernels must be odd')
        _integer(self.tile_size,'tile_size',1,64)
        _number(self.constant,'constant',-255,255)
        _number(self.clip_limit,'clip_limit',0.01,100)


@dataclass(frozen=True)
class OcrStrategy:
    name: str
    preprocessing: Preprocessing
    psm: int
    whitelist: str
    language: str = 'eng'

    def __post_init__(self):
        try: validate_identifier(self.name)
        except ValueError: raise ConfigurationError('Invalid OCR strategy identifier') from None
        if not isinstance(self.preprocessing,Preprocessing): raise ConfigurationError('Invalid preprocessing settings')
        if type(self.psm) is not int or self.psm not in range(3,14): raise ConfigurationError('Unsupported OCR PSM')
        if not isinstance(self.whitelist,str) or not 1 <= len(self.whitelist) <= 128 or any(ord(c)<32 or ord(c)==127 for c in self.whitelist):
            raise ConfigurationError('Invalid OCR whitelist')
        if not isinstance(self.language,str) or len(self.language)>64 or re.fullmatch(r'[A-Za-z0-9_]+(?:\+[A-Za-z0-9_]+)*',self.language) is None:
            raise ConfigurationError('Invalid OCR language')


@dataclass(frozen=True)
class FieldStrategies:
    field: str
    strategies: tuple[OcrStrategy,...]

    def __post_init__(self):
        if not isinstance(self.field,str) or self.field not in {'date','hour','weekday'}: raise ConfigurationError('Unsupported recognition field')
        if not isinstance(self.strategies,tuple) or not 2 <= len(self.strategies) <= 8 or any(not isinstance(s,OcrStrategy) for s in self.strategies):
            raise ConfigurationError('Each field needs 2–8 evidence strategies')
        if len({s.name for s in self.strategies}) != len(self.strategies): raise ConfigurationError('Duplicate strategy name')


@dataclass(frozen=True)
class RecognitionLimits:
    timeout_seconds: float = 5.0
    frame_seconds: float = 30.0
    max_attempts: int = 12
    max_roi_pixels: int = 1_000_000
    max_processed_pixels: int = 16_000_000
    max_output_bytes: int = 1_048_576

    def __post_init__(self):
        for name in ['timeout_seconds','frame_seconds']:
            _number(getattr(self,name),name,0.01,3600)
        for name, maximum in [('max_attempts',24),('max_roi_pixels',16_000_000),('max_processed_pixels',64_000_000),('max_output_bytes',8_388_608)]:
            _integer(getattr(self,name),name,1,maximum)


@dataclass(frozen=True)
class RecognitionSettings:
    precision: str
    date_format: str
    fields: tuple[FieldStrategies,...]
    limits: RecognitionLimits = RecognitionLimits()
    mode: str = 'primary_fallback'
    minimum_attempts: int = 2
    weekday_tokens: tuple[str,...] = ('MON','TUE','WED','THU','FRI','SAT','SUN')

    def __post_init__(self):
        if self.precision != 'hour': raise ConfigurationError('Only hour recognition precision is implemented')
        # Reuse the existing numeric directive grammar; append only the independent hour.
        if not isinstance(self.date_format,str) or any(t in self.date_format for t in ['%H','%M','%S','%f','%z']):
            raise ConfigurationError('Expected independent numeric date format')
        _validate_formats((self.date_format+' %H',))
        if not isinstance(self.mode,str) or self.mode not in {'primary_fallback','exhaustive'}: raise ConfigurationError('Unsupported recognition mode')
        _integer(self.minimum_attempts,'minimum_attempts',2,8)
        if not isinstance(self.fields,tuple) or not 2 <= len(self.fields) <= 3 or any(not isinstance(f,FieldStrategies) for f in self.fields):
            raise ConfigurationError('Invalid recognition fields')
        names={f.field for f in self.fields}
        if not {'date','hour'} <= names or len(names)!=len(self.fields): raise ConfigurationError('Date/hour strategies required; fields unique')
        if not isinstance(self.limits,RecognitionLimits): raise ConfigurationError('Invalid recognition limits')
        if any(len(f.strategies)<self.minimum_attempts for f in self.fields) or sum(self.minimum_attempts for _ in self.fields)>self.limits.max_attempts:
            raise ConfigurationError('Recognition budget cannot collect minimum evidence')
        if not isinstance(self.weekday_tokens,tuple) or len(self.weekday_tokens)!=7 or any(not isinstance(t,str) or not 1<=len(t)<=32 or not t.isalpha() for t in self.weekday_tokens) or len({t.casefold() for t in self.weekday_tokens})!=7:
            raise ConfigurationError('Seven unique weekday tokens required')


def load_recognition_settings(data) -> RecognitionSettings:
    try:
        if not isinstance(data,dict) or set(data)-{'precision','date_format','fields','limits','mode','minimum_attempts','weekday_tokens'}:
            raise ConfigurationError('Invalid recognition fields')
        groups=data['fields']
        if not isinstance(groups,dict): raise ConfigurationError('Invalid strategy fields')
        fields=[]
        for field, values in groups.items():
            if not isinstance(values,list): raise ConfigurationError('Expected strategy list')
            strategies=[]
            for value in values:
                item=dict(value)
                preprocessing=Preprocessing(**item.pop('preprocessing'))
                strategies.append(OcrStrategy(preprocessing=preprocessing,**item))
            fields.append(FieldStrategies(field,tuple(strategies)))
        options={k:v for k,v in data.items() if k not in {'fields','limits','weekday_tokens'}}
        return RecognitionSettings(fields=tuple(fields),limits=RecognitionLimits(**data.get('limits',{})),
            weekday_tokens=tuple(data.get('weekday_tokens',('MON','TUE','WED','THU','FRI','SAT','SUN'))),**options)
    except ConfigurationError: raise
    except (TypeError,ValueError,KeyError): raise ConfigurationError('Invalid recognition configuration') from None
