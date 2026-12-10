"""FR-OCR-001–005: real local Tesseract on synthetic timestamps and offline CLI."""

from datetime import date
from fractions import Fraction
import hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
import pytest

from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion.frames import FrameData,DecodedFrame,FrameProvenance
from baufortschritt.ingestion.models import ContentFingerprint
from baufortschritt.ingestion.progress import ProcessingState
from baufortschritt.timestamps.recognition import TimestampRecognizer

pytestmark=pytest.mark.integration


def synthetic(background):
    import cv2,numpy as np
    if background=='gradient':
        value=np.tile(np.linspace(155,255,320,dtype=np.uint8),(60,1))
        image=np.repeat(value[:,:,None],3,axis=2)
    else: image=np.full((60,320,3),background,np.uint8)
    foreground=(255,255,255) if background==40 else (0,0,0)
    cv2.putText(image,'2026-05-08',(8,40),cv2.FONT_HERSHEY_SIMPLEX,1,foreground,2)
    cv2.putText(image,'12',(248,40),cv2.FONT_HERSHEY_SIMPLEX,1,foreground,2)
    return image


def require_tesseract():
    if not shutil.which('tesseract'): pytest.skip('Already-installed Tesseract required; no downloads')
    result=subprocess.run(['tesseract','--list-langs'],capture_output=True,text=True,timeout=5)
    if result.returncode or 'eng' not in result.stdout.splitlines(): pytest.skip('Installed English tessdata required')


@pytest.mark.parametrize('background',[255,180,'gradient'])
def test_native_synthetic_timestamp_candidates(repository_root,background):
    require_tesseract()
    image=synthetic(background)
    payload=image.tobytes()
    profile=load_camera_profile(repository_root/'configs/profiles/synthetic-ocr.toml')
    provenance=FrameProvenance('synthetic-ocr',ContentFingerprint(hashlib.sha256(payload).hexdigest(),len(payload)),profile.project_id,profile.camera_id,0,1)
    frame=DecodedFrame(provenance,FrameData(320,60,payload),None)
    result=TimestampRecognizer().recognize(frame,profile)
    assert result.state==ProcessingState.COMPLETED
    assert len(result.fields[0].attempts)>=2 and len(result.fields[1].attempts)>=2
    assert date(2026,5,8) in {c.value for c in result.fields[0].candidates}
    assert 12 in {c.value for c in result.fields[1].candidates}
    assert all(not c.verified for field in result.fields for c in field.candidates)
    assert all(bool(a.response.engine_version) for f in result.fields for a in f.attempts if a.response)
    assert frame.image.pixels is payload


def test_native_dark_case_is_unverified_and_diagnostic_strategy_can_recover(repository_root,tmp_path):
    require_tesseract()
    from dataclasses import replace
    from baufortschritt.core.ocr_config import Preprocessing
    from baufortschritt.timestamps.benchmark import run_benchmark
    import cv2
    profile=load_camera_profile(repository_root/'configs/profiles/synthetic-ocr.toml')
    date_group,hour=profile.recognition.fields
    raw=replace(hour.strategies[0],name='hour-gray-diagnostic',psm=7,preprocessing=Preprocessing('grayscale',scale=4))
    profile=replace(profile,recognition=replace(profile.recognition,mode='exhaustive',fields=(date_group,replace(hour,strategies=hour.strategies+(raw,)))))
    inputs=tmp_path/'images';inputs.mkdir()
    assert cv2.imwrite(str(inputs/'dark.png'),synthetic(40))
    truth=tmp_path/'truth.csv'
    truth.write_text('sample_id,file,date,hour\ndark-one,dark.png,2026-05-08,12\n')
    output=tmp_path/'evaluation'
    summary=run_benchmark(inputs,profile,truth,output)
    record=json.loads((output/'evidence.jsonl').read_text())
    hour=record['evidence']['fields'][1]
    assert len(hour['attempts'])==3
    assert all(not a['candidate']['verified'] for a in hour['attempts'] if a['candidate'])
    assert summary['per_method']['hour/hour-gray-diagnostic']['exact_matches']==1
    assert summary['per_field']['hour']['potential_recovery_frames']==1
    if any(a['candidate'] and a['candidate']['value']!=12 for a in hour['attempts']):
        assert hour['status']=='conflicting_candidates'
        assert summary['per_field']['hour']['valid_but_incorrect_frames']==1
    assert summary['automatic_recognition_accuracy'] is None


def test_real_benchmark_cli_on_synthetic_ground_truth(tmp_path,repository_root):
    require_tesseract()
    import cv2
    image_root=tmp_path/'images';image_root.mkdir()
    assert cv2.imwrite(str(image_root/'synthetic.png'),synthetic(255))
    truth=tmp_path/'ground-truth.csv'
    truth.write_text('sample_id,file,date,hour,capture_slot\nsynthetic-one,synthetic.png,2026-05-08,12,synthetic-slot\n')
    output=tmp_path/'evaluation'
    args=[sys.executable,'-m','baufortschritt.timestamps.benchmark','--input-root',str(image_root),
        '--profile',str(repository_root/'configs/profiles/synthetic-ocr.toml'),'--ground-truth',str(truth),'--output',str(output)]
    result=subprocess.run(args,cwd=repository_root,env=dict(os.environ,PYTHONPATH=str(repository_root/'src')),capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr
    summary=json.loads((output/'summary.json').read_text())
    assert summary['frames_processed']==1 and summary['attempts']==4
    assert summary['per_field']['hour']['potential_recovery_frames']==1
    assert summary['automatic_recognition_accuracy'] is None
    assert str(tmp_path) not in result.stdout+result.stderr
    policy_args=args.copy()
    policy_args[policy_args.index('--output')+1]=str(tmp_path/'policy-evaluation')
    policy_args+=['--validation-policy',str(repository_root/'configs/profiles/synthetic-validation.toml')]
    evaluated=subprocess.run(policy_args,cwd=repository_root,env=dict(os.environ,PYTHONPATH=str(repository_root/'src')),capture_output=True,text=True,timeout=15)
    assert evaluated.returncode==0,evaluated.stderr
    policy_summary=json.loads((tmp_path/'policy-evaluation'/'summary.json').read_text())
    assert policy_summary['validation']['review_required']==1
    assert policy_summary['validation']['validated']==0
    assert policy_summary['validation']['unique_labeled_slots']==1
    assert (tmp_path/'policy-evaluation'/'decisions.jsonl').is_file()
    repeat=subprocess.run(args,cwd=repository_root,env=dict(os.environ,PYTHONPATH=str(repository_root/'src')),capture_output=True,text=True,timeout=10)
    assert repeat.returncode==2 and str(tmp_path) not in repeat.stderr


def test_recognition_import_and_schema_without_optional_stacks(tmp_path,repository_root):
    script='''
import importlib.abc,sys
from pathlib import Path
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'cv2','numpy','av','fastapi','sqlalchemy','alembic','pytesseract','backend','frontend','experiments'}:
            raise RuntimeError('Forbidden dependency')
sys.meta_path.insert(0,Block())
sys.path.insert(0,sys.argv[1])
from baufortschritt.core.config import load_camera_profile
from baufortschritt.timestamps import TimestampRecognizer
profile=load_camera_profile(Path(sys.argv[2]))
assert profile.recognition.precision=='hour'
TimestampRecognizer()
'''
    result=subprocess.run([sys.executable,'-I','-B','-c',script,str(repository_root/'src'),str(repository_root/'configs/profiles/synthetic-ocr.toml')],
        cwd=tmp_path,capture_output=True,text=True,timeout=10)
    assert result.returncode==0,result.stderr


def test_native_sequential_video_to_ocr_evidence(tmp_path,repository_root):
    require_tesseract()
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('Already-installed native video tools required')
    from baufortschritt.ingestion import SourceInventory,AuthorizedLocalSource,VideoIngestor
    from baufortschritt.timestamps.recognition import RecognitionConsumer
    path=tmp_path/'synthetic-overlay.webm'
    image=synthetic(255)
    encoded=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24',
        '-video_size','320x60','-framerate','5','-i','pipe:0','-c:v','libvpx-vp9','-lossless','1','-threads','1',str(path)],
        input=image.tobytes()*2,capture_output=True,timeout=10)
    assert encoded.returncode==0
    profile=load_camera_profile(repository_root/'configs/profiles/synthetic-ocr.toml')
    source=AuthorizedLocalSource(tmp_path,path)
    registration=SourceInventory().register(source,project_id=profile.project_id,camera_id=profile.camera_id,profile=profile).registration
    records=[]
    consumer=RecognitionConsumer(TimestampRecognizer(),profile,records.append)
    result=VideoIngestor().run(source,registration,consumer)
    assert result.progress.state==ProcessingState.COMPLETED and len(records)==2
    assert [r.provenance.ordinal for r in records]==[1,2]
    assert records[0].pts==0 and records[1].pts*records[1].time_base==Fraction(1,5)
    assert all(12 in {c.value for c in r.fields[1].candidates} for r in records)
    assert result.progress.consumer_seconds>0 and consumer.progress.frames_processed==2


    # FR-VAL-007: real decoder -> native OCR -> validation -> finalized evidence.
    from baufortschritt.timestamps.validation import ValidationPolicy, Reason, run_validated_video
    decisions=[]
    validated=run_validated_video(VideoIngestor(),source,registration,TimestampRecognizer(),profile,
                                  ValidationPolicy(),decisions.append,
                                  ordered_sources=frozenset({registration.source_id}))
    assert validated.ingestion.progress.state==ProcessingState.COMPLETED
    assert validated.validation.received==validated.validation.emitted==2
    assert validated.validation.review_required==2 and validated.validation.validated==0
    assert validated.validation.buffered==0
    assert [d.frame.ordinal for d in decisions]==[1,2]
    assert Reason.REPEATED in decisions[1].reasons
    assert decisions[0].evidence.pts==0 and decisions[1].evidence.pts*decisions[1].evidence.time_base==Fraction(1,5)
    assert all(d.selected is None for d in decisions)

    from baufortschritt.ingestion.progress import CancellationToken
    token=CancellationToken(); partial=[]
    def cancel_after_emission(decision):
        partial.append(decision)
        token.cancel()
    cancelled=run_validated_video(VideoIngestor(),source,registration,TimestampRecognizer(),profile,
                                  ValidationPolicy(),cancel_after_emission,cancellation=token)
    assert cancelled.ingestion.progress.state==ProcessingState.CANCELLED
    assert cancelled.validation.state==ProcessingState.CANCELLED
    assert cancelled.validation.received==cancelled.validation.emitted==len(partial)
    assert cancelled.validation.buffered==0 and Reason.PARTIAL_RUN in partial[-1].reasons
