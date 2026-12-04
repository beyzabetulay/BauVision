"""Local bounded binary pipes and TSV evidence; no files or shell invocation."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import subprocess
from threading import Event, Thread
import time

from baufortschritt.core.ocr_config import OcrStrategy, RecognitionLimits
from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.progress import CancellationToken
from baufortschritt.timestamps.models import GrayImage, OcrResponse, OcrWord
from baufortschritt.timestamps.preprocessing import encode_png


@dataclass(frozen=True)
class ProcessOutput:
    returncode: int
    stdout: bytes


def run_local(arguments, payload: bytes, timeout: float, limit: int, token: CancellationToken) -> ProcessOutput:
    if token.is_cancelled(): raise InventoryError(ErrorCode.CANCELLED)
    try:
        process=subprocess.Popen(arguments,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,shell=False)
    except FileNotFoundError: raise InventoryError(ErrorCode.OCR_MISSING) from None
    except OSError: raise InventoryError(ErrorCode.OCR_FAILED) from None
    output=bytearray()
    excessive,io_failed=Event(),Event()
    def drain(stream, cap, retain):
        seen=0
        try:
            while block:=stream.read(4096):
                seen+=len(block)
                if retain and len(output)<cap: output.extend(block[:cap-len(output)])
                if seen>cap: excessive.set()
        except OSError: io_failed.set()
    def write():
        try:
            process.stdin.write(payload)
            process.stdin.close()
        except (BrokenPipeError,OSError): pass
    threads=[Thread(target=drain,args=(process.stdout,limit,True),daemon=True),
             Thread(target=drain,args=(process.stderr,min(limit,16384),False),daemon=True),
             Thread(target=write,daemon=True)]
    started=time.monotonic()
    try:
        for thread in threads: thread.start()
        while process.poll() is None:
            if token.is_cancelled(): raise InventoryError(ErrorCode.CANCELLED)
            if excessive.is_set(): raise InventoryError(ErrorCode.RESOURCE_LIMIT)
            if time.monotonic()-started>timeout: raise InventoryError(ErrorCode.OCR_TIMEOUT)
            time.sleep(0.01)
        for thread in threads: thread.join(timeout=1)
        if any(thread.is_alive() for thread in threads) or io_failed.is_set(): raise InventoryError(ErrorCode.OCR_FAILED)
        if excessive.is_set(): raise InventoryError(ErrorCode.RESOURCE_LIMIT)
        if token.is_cancelled(): raise InventoryError(ErrorCode.CANCELLED)
        return ProcessOutput(process.returncode,bytes(output))
    finally:
        if process.poll() is None: process.kill()
        process.wait(timeout=5)
        for stream in (process.stdin,process.stdout,process.stderr):
            try: stream.close()
            except OSError: pass
        for thread in threads:
            if thread.ident is not None: thread.join(timeout=1)


def parse_tsv(payload: bytes, version: str) -> OcrResponse:
    try: raw=payload.decode('utf-8',errors='strict')
    except UnicodeError: raise InventoryError(ErrorCode.OCR_ENCODING) from None
    lines=raw.splitlines()
    header='level page_num block_num par_num line_num word_num left top width height conf text'.split()
    if not lines or lines[0].split('\t')!=header: raise InventoryError(ErrorCode.OCR_MALFORMED)
    words=[]
    grouped=[]
    last=None
    try:
        for line in lines[1:]:
            if not line: continue
            row=line.split('\t',11)
            if len(row)!=12: raise ValueError()
            values=[int(value) for value in row[:10]]
            if not 1<=values[0]<=5 or any(value<0 for value in values[1:]): raise ValueError()
            confidence=Decimal(row[10])
            if not confidence.is_finite() or not (confidence==-1 or 0<=confidence<=100): raise ValueError()
            if values[0]!=5 or not row[11]: continue
            word=OcrWord(row[11],None if confidence==-1 else confidence,tuple(values[6:10]))
            words.append(word)
            key=tuple(values[1:5])
            if last is not None: grouped.append('\n' if key!=last else ' ')
            grouped.append(word.text)
            last=key
    except (ValueError,InvalidOperation): raise InventoryError(ErrorCode.OCR_MALFORMED) from None
    return OcrResponse(''.join(grouped),raw,tuple(words),version)


@dataclass(frozen=True)
class TesseractConfig:
    executable: str | Path = field(default='tesseract',repr=False)

    def __post_init__(self):
        if not isinstance(self.executable,(str,Path)) or not str(self.executable) or '\0' in str(self.executable): raise ValueError('Invalid OCR executable')


class TesseractBackend:
    engine_name='tesseract'

    def __init__(self, config: TesseractConfig | None=None, *, runner=run_local):
        self.config=config or TesseractConfig()
        self.runner=runner
        self._version=None
        self._languages=None

    @property
    def engine_version(self):
        return self._version

    def _invoke(self, arguments, payload, limits, token):
        try:
            result=self.runner([str(self.config.executable),*arguments],payload,limits.timeout_seconds,limits.max_output_bytes,token)
        except InventoryError: raise
        except FileNotFoundError: raise InventoryError(ErrorCode.OCR_MISSING) from None
        except subprocess.TimeoutExpired: raise InventoryError(ErrorCode.OCR_TIMEOUT) from None
        except (OSError,ValueError,UnicodeError): raise InventoryError(ErrorCode.OCR_FAILED) from None
        if not isinstance(result,ProcessOutput) or result.returncode!=0: raise InventoryError(ErrorCode.OCR_FAILED)
        if not isinstance(result.stdout,bytes) or len(result.stdout)>limits.max_output_bytes: raise InventoryError(ErrorCode.OCR_MALFORMED)
        return result.stdout

    def recognize(self, image: GrayImage, strategy: OcrStrategy, limits: RecognitionLimits, token: CancellationToken) -> OcrResponse:
        if not isinstance(image,GrayImage) or image.width*image.height>limits.max_processed_pixels: raise InventoryError(ErrorCode.OCR_INPUT)
        if token.is_cancelled(): raise InventoryError(ErrorCode.CANCELLED)
        if self._version is None:
            raw=self._invoke(['--version'],b'',limits,token)
            match=re.match(rb'tesseract ([A-Za-z0-9._+-]{1,64})(?:\s|$)',raw)
            if match is None: raise InventoryError(ErrorCode.OCR_MALFORMED)
            self._version=match[1].decode('ascii')
        if self._languages is None:
            raw=self._invoke(['--list-langs'],b'',limits,token)
            try: lines=raw.decode('utf-8',errors='strict').splitlines()
            except UnicodeError: raise InventoryError(ErrorCode.OCR_ENCODING) from None
            self._languages={line for line in lines if re.fullmatch(r'[A-Za-z0-9_]+',line)}
        if not set(strategy.language.split('+'))<=self._languages: raise InventoryError(ErrorCode.OCR_LANGUAGE)
        payload=encode_png(image)
        raw=self._invoke(['stdin','stdout','-l',strategy.language,'--psm',str(strategy.psm),
            '-c','tessedit_char_whitelist='+strategy.whitelist,'tsv'],payload,limits,token)
        return parse_tsv(raw,self._version)
