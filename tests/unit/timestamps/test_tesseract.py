"""FR-OCR-003: bounded binary subprocess boundary, TSV and confidence semantics."""

from decimal import Decimal
import subprocess,sys
from threading import Timer
import pytest

from baufortschritt.core.ocr_config import RecognitionLimits
from baufortschritt.ingestion.errors import ErrorCode,InventoryError
from baufortschritt.ingestion.progress import CancellationToken
from baufortschritt.timestamps.models import GrayImage
from baufortschritt.timestamps.tesseract import ProcessOutput,TesseractBackend,TesseractConfig,parse_tsv,run_local

HEADER='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n'

def tsv(text='12',confidence='91.25'):
    return (HEADER+f'5\t1\t1\t1\t1\t1\t0\t0\t10\t10\t{confidence}\t{text}\n').encode()


def test_tsv_raw_text_and_confidence_not_probability():
    response=parse_tsv(tsv(),'synthetic')
    assert response.raw_text=='12' and response.raw_tsv==tsv().decode()
    assert response.words[0].confidence==Decimal('91.25')
    assert parse_tsv(tsv(confidence='-1'),'synthetic').words[0].confidence is None
    assert parse_tsv(HEADER.encode(),'synthetic').raw_text==''


@pytest.mark.parametrize('payload,code',[(b'\xff',ErrorCode.OCR_ENCODING),(b'',ErrorCode.OCR_MALFORMED),
    (b'wrong',ErrorCode.OCR_MALFORMED),(tsv(confidence='NaN'),ErrorCode.OCR_MALFORMED),
    (tsv(confidence='101'),ErrorCode.OCR_MALFORMED),(HEADER.encode()+b'5\t1\n',ErrorCode.OCR_MALFORMED)])
def test_malformed_tsv_and_encoding(payload,code):
    with pytest.raises(InventoryError) as error: parse_tsv(payload,'synthetic')
    assert error.value.code==code


def runner_with(output, calls):
    def run(arguments,payload,timeout,limit,token):
        calls.append((arguments,payload,timeout,limit))
        if '--version' in arguments: return ProcessOutput(0,b'tesseract 5.5.5\n')
        if '--list-langs' in arguments: return ProcessOutput(0,b'List of available languages in synthetic path (1):\neng\n')
        if isinstance(output,Exception): raise output
        return output
    return run


def test_adapter_arguments_memory_png_and_version_cache(ocr_profile):
    calls=[]
    backend=TesseractBackend(TesseractConfig('synthetic executable'),runner=runner_with(ProcessOutput(0,tsv()),calls))
    strategy=ocr_profile.recognition.fields[1].strategies[0]
    limits=ocr_profile.recognition.limits
    for _ in range(2): assert backend.recognize(GrayImage(40,40,b'1'*1600),strategy,limits,CancellationToken()).raw_text=='12'
    assert len(calls)==4
    arguments,payload,timeout,limit=calls[-1]
    assert arguments[:3]==['synthetic executable','stdin','stdout']
    assert arguments[-1]=='tsv' and '--psm' in arguments
    assert 'tessedit_char_whitelist=0123456789' in arguments
    assert payload.startswith(b'\x89PNG') and timeout==limits.timeout_seconds
    assert 'synthetic executable' not in repr(backend.config)


@pytest.mark.parametrize('output,code',[(ProcessOutput(1,b'private'),ErrorCode.OCR_FAILED),
    (FileNotFoundError('private'),ErrorCode.OCR_MISSING),(subprocess.TimeoutExpired('private',1),ErrorCode.OCR_TIMEOUT),
    (ProcessOutput(0,b'bad TSV'),ErrorCode.OCR_MALFORMED)])
def test_adapter_failures_are_sanitized(ocr_profile,output,code):
    backend=TesseractBackend(runner=runner_with(output,[]))
    with pytest.raises(InventoryError) as error:
        backend.recognize(GrayImage(40,40,b'1'*1600),ocr_profile.recognition.fields[1].strategies[0],ocr_profile.recognition.limits,CancellationToken())
    assert error.value.code==code and 'private' not in str(error.value)


def test_missing_language_and_encoding_failure(ocr_profile,monkeypatch):
    from dataclasses import replace
    import baufortschritt.timestamps.tesseract as module
    backend=TesseractBackend(runner=runner_with(ProcessOutput(0,tsv()),[]))
    strategy=ocr_profile.recognition.fields[1].strategies[0]
    with pytest.raises(InventoryError) as error:
        backend.recognize(GrayImage(40,40,b'1'*1600),replace(strategy,language='zz_missing'),ocr_profile.recognition.limits,CancellationToken())
    assert error.value.code==ErrorCode.OCR_LANGUAGE
    def fail(image): raise InventoryError(ErrorCode.OCR_ENCODING)
    monkeypatch.setattr(module,'encode_png',fail)
    with pytest.raises(InventoryError) as error:
        backend.recognize(GrayImage(40,40,b'1'*1600),strategy,ocr_profile.recognition.limits,CancellationToken())
    assert error.value.code==ErrorCode.OCR_ENCODING


@pytest.mark.parametrize('script,timeout,limit,code',[
    ('import time; time.sleep(10)',.05,1000,ErrorCode.OCR_TIMEOUT),
    ('import sys; sys.stdout.buffer.write(b"x"*1000000)',2,1000,ErrorCode.RESOURCE_LIMIT),
    ('import sys; sys.stderr.buffer.write(b"x"*1000000)',2,1000,ErrorCode.RESOURCE_LIMIT),
])
def test_real_local_process_limits_and_cleanup(script,timeout,limit,code,monkeypatch):
    import baufortschritt.timestamps.tesseract as module
    real=module.subprocess.Popen
    children=[]
    def spawn(*args,**kwargs):
        assert kwargs['shell'] is False
        child=real(*args,**kwargs);children.append(child);return child
    monkeypatch.setattr(module.subprocess,'Popen',spawn)
    with pytest.raises(InventoryError) as error: run_local([sys.executable,'-c',script],b'',timeout,limit,CancellationToken())
    assert error.value.code==code
    assert all(c.poll() is not None and c.stdin.closed and c.stdout.closed and c.stderr.closed for c in children)


def test_real_process_cancellation_and_missing_executable():
    token=CancellationToken()
    timer=Timer(.05,token.cancel);timer.start()
    try:
        with pytest.raises(InventoryError) as error: run_local([sys.executable,'-c','import time; time.sleep(10)'],b'',2,1000,token)
        assert error.value.code==ErrorCode.CANCELLED
    finally: timer.join()
    with pytest.raises(InventoryError) as error: run_local(['synthetic-no-such-ocr-executable'],b'',1,1000,CancellationToken())
    assert error.value.code==ErrorCode.OCR_MISSING
