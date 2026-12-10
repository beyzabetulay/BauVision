"""Local user-operated evaluation. Ground truth never enters candidate generation."""

import argparse
from contextlib import ExitStack
from dataclasses import asdict
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import time

from baufortschritt import __version__
from baufortschritt.core.config import ConfigurationError, load_camera_profile
from baufortschritt.core.identifiers import SourceId, validate_identifier
from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.fingerprint import fingerprint_file, resolve_source
from baufortschritt.ingestion.frames import DecodedFrame, FrameData, FrameProvenance
from baufortschritt.ingestion.models import AuthorizedLocalSource, CameraProfileReference
from baufortschritt.ingestion.progress import CancellationToken, ProcessingState
from baufortschritt.timestamps.evidence import evidence_json
from baufortschritt.timestamps.models import AttemptStatus
from baufortschritt.timestamps.recognition import TimestampRecognizer, parse_candidate
from baufortschritt.timestamps.roi import image_libraries
from baufortschritt.timestamps.tesseract import TesseractBackend, TesseractConfig

MAX_IMAGE_BYTES=32*1024*1024
MAX_IMAGE_PIXELS=16_000_000
MAX_CSV_BYTES=8*1024*1024
MAX_ROWS=100_000


def _labels(truth:Path, profile):
    try:
        with truth.open('rb') as handle: raw=handle.read(MAX_CSV_BYTES+1)
        if len(raw)>MAX_CSV_BYTES: raise ValueError()
        reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
        if reader.fieldnames is None or len(set(reader.fieldnames))!=len(reader.fieldnames) or not {'sample_id','file'}<=set(reader.fieldnames) or set(reader.fieldnames)-{'sample_id','file','date','hour','weekday','capture_slot'}:
            raise ValueError()
        rows=[]
        seen=set()
        slots={}
        enabled={g.field for g in profile.recognition.fields}
        for row in reader:
            if len(rows)>=MAX_ROWS or None in row or any(v is None for v in row.values()): raise ValueError()
            validate_identifier(row['sample_id'])
            if row['sample_id'] in seen or not row['file'] or '\0' in row['file'] or len(row['file'])>4096: raise ValueError()
            seen.add(row['sample_id'])
            labels={}
            for name in ('date','hour','weekday'):
                value=row.get(name,'')
                if value:
                    if name not in enabled: raise ValueError()
                    candidate=parse_candidate(name,value,profile)
                    if candidate is None: raise ValueError()
                    labels[name]=candidate.value
            slot=row.get('capture_slot','')
            if len(slot)>128 or any(ord(c)<32 for c in slot): raise ValueError()
            if slot:
                for name,value in labels.items():
                    key=(slot,name)
                    if key in slots and slots[key]!=value: raise ValueError()
                    slots[key]=value
            rows.append((row,labels))
        if not rows: raise ValueError()
        return rows,hashlib.sha256(raw).hexdigest()
    except (OSError,ValueError,csv.Error,UnicodeError):
        raise InventoryError(ErrorCode.OCR_INPUT) from None


def load_evaluation_frame(root:Path, relative:str, sample_id:str, profile):
    reference=AuthorizedLocalSource(root,Path(relative))
    if reference.path.is_absolute(): raise InventoryError(ErrorCode.OUTSIDE_ROOT)
    path=resolve_source(reference)
    if path.suffix.lower() not in {'.png','.jpg','.jpeg'}: raise InventoryError(ErrorCode.UNSUPPORTED_TYPE)
    fingerprint=fingerprint_file(reference)
    if fingerprint.content.size_bytes>MAX_IMAGE_BYTES: raise InventoryError(ErrorCode.RESOURCE_LIMIT)
    with path.open('rb') as stream: payload=stream.read(MAX_IMAGE_BYTES+1)
    if len(payload)!=fingerprint.content.size_bytes or hashlib.sha256(payload).hexdigest()!=fingerprint.content.sha256:
        raise InventoryError(ErrorCode.SOURCE_CHANGED)
    cv2,np=image_libraries()
    try: bgr=cv2.imdecode(np.frombuffer(payload,dtype=np.uint8),cv2.IMREAD_COLOR|cv2.IMREAD_IGNORE_ORIENTATION)
    except cv2.error: raise InventoryError(ErrorCode.OCR_INPUT) from None
    if bgr is None or bgr.size==0: raise InventoryError(ErrorCode.OCR_INPUT)
    height,width=bgr.shape[:2]
    if width*height>MAX_IMAGE_PIXELS: raise InventoryError(ErrorCode.RESOURCE_LIMIT)
    rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
    # Evaluation-image identity, not a claimed video registration/PTS.
    identifier=SourceId('eval_'+hashlib.sha256(sample_id.encode()).hexdigest()[:32])
    provenance=FrameProvenance(identifier,fingerprint.content,profile.project_id,profile.camera_id,0,1)
    return DecodedFrame(provenance,FrameData(width,height,rgb.tobytes()),None)


def run_benchmark(input_root:Path,profile,ground_truth:Path,output:Path,*,recognizer=None,cancellation=None,validation_policy=None):
    if profile.recognition is None: raise ConfigurationError('Benchmark requires recognition settings')
    rows,truth_digest=_labels(ground_truth,profile)
    engine=recognizer if recognizer is not None else TimestampRecognizer()
    token=cancellation if cancellation is not None else CancellationToken()
    summary={'schema_version':1,'engine_version':__version__,'profile_sha256':CameraProfileReference.from_profile(profile).sha256,
        'ground_truth_sha256':truth_digest,'input_kind':'still_image_evaluation','state':'completed',
        'frames_requested':len(rows),'frames_processed':0,'unreadable_images':0,'attempts':0,'parsed_candidates':0,
        'empty_outputs':0,'malformed_outputs':0,'execution_failures':0,'conflicting_fields':0,
        'per_method':{},'per_field':{},'unique_capture_slots':{},'selection_policy':None,
        'automatic_recognition_accuracy':None}
    policy_evaluation = None
    if validation_policy is not None:
        from baufortschritt.timestamps.validation.evaluation import PolicyEvaluation
        policy_evaluation = PolicyEvaluation(rows)
        summary['selection_policy'] = validation_policy.version
        summary['validation_policy_sha256'] = validation_policy.sha256
    recovered_slots=set()
    slot_labels={(row['capture_slot'],name) for row,labels in rows if row.get('capture_slot') for name in labels}
    for _,labels in rows:
        for name in labels:
            stats=summary['per_field'].setdefault(name,{'labeled_frames':0,'processed_labeled_frames':0,'potential_recovery_frames':0,'valid_but_incorrect_frames':0})
            stats['labeled_frames']+=1
    started=time.monotonic()
    durations=[]  # At most MAX_ROWS bounded scalar timings, never images/evidence queues.
    try:
        output.mkdir(exist_ok=False)
        with ExitStack() as stack:
            report = stack.enter_context((output/'evidence.jsonl').open('x',encoding='utf-8'))
            decisions = stack.enter_context((output/'decisions.jsonl').open('x',encoding='utf-8')) if validation_policy is not None else None
            for row,labels in rows:
                if token.is_cancelled(): summary['state']='cancelled'; break
                tick=time.monotonic()
                try:
                    frame=load_evaluation_frame(input_root,row['file'],row['sample_id'],profile)
                    evidence=engine.recognize(frame,profile,cancellation=token)
                except (InventoryError,OSError) as error:
                    summary['unreadable_images']+=1
                    report.write(json.dumps({'sample_id':row['sample_id'],'input_error':error.code.value if isinstance(error,InventoryError) else ErrorCode.UNREADABLE.value})+'\n')
                    continue
                # Complete the policy decision before any access to this row's labels.
                decision = None
                if validation_policy is not None:
                    from baufortschritt.timestamps.validation.contracts import ExpectedSource
                    from baufortschritt.timestamps.validation.engine import TimestampValidator
                    decision = TimestampValidator(profile,validation_policy,ExpectedSource(frame.provenance)).validate(evidence)
                    decisions.write('{"sample_id":'+json.dumps(row['sample_id'])+',"decision":'+evidence_json(decision)+'}\n')
                summary['frames_processed']+=1
                report.write('{"sample_id":'+json.dumps(row['sample_id'])+',"evidence":'+evidence_json(evidence)+'}\n')
                durations.append(time.monotonic()-tick)
                # Evaluation starts only after candidate generation and validation returned.
                if decision is not None:
                    policy_evaluation.score(decision,labels,row.get('capture_slot',''))
                for field in evidence.fields:
                    summary['conflicting_fields']+=int(len(field.candidates)>1)
                    label=labels.get(field.field)
                    field_stats=summary['per_field'].setdefault(field.field,{'labeled_frames':0,'processed_labeled_frames':0,'potential_recovery_frames':0,'valid_but_incorrect_frames':0})
                    if label is not None:
                        field_stats['processed_labeled_frames']+=1
                        if any(c.value==label for c in field.candidates):
                            field_stats['potential_recovery_frames']+=1
                            if row.get('capture_slot'): recovered_slots.add((row['capture_slot'],field.field))
                        if any(c.value!=label for c in field.candidates): field_stats['valid_but_incorrect_frames']+=1
                    for attempt in field.attempts:
                        summary['attempts']+=1
                        for state,key in [(AttemptStatus.PARSED,'parsed_candidates'),(AttemptStatus.EMPTY,'empty_outputs'),(AttemptStatus.MALFORMED,'malformed_outputs'),(AttemptStatus.ERROR,'execution_failures')]:
                            summary[key]+=int(attempt.status==state)
                        method=summary['per_method'].setdefault(field.field+'/'+attempt.strategy.name,{'attempts':0,'labeled_attempts':0,'exact_matches':0,'valid_but_incorrect':0})
                        method['attempts']+=1
                        if label is not None:
                            method['labeled_attempts']+=1
                            if attempt.candidate is not None:
                                method['exact_matches']+=int(attempt.candidate.value==label)
                                method['valid_but_incorrect']+=int(attempt.candidate.value!=label)
                if evidence.state!=ProcessingState.COMPLETED: summary['state']=evidence.state.value
                if evidence.state==ProcessingState.CANCELLED: break
            if summary['unreadable_images'] and summary['state']=='completed': summary['state']='completed_with_input_errors'
        for name in ('date','hour','weekday'):
            summary['unique_capture_slots'][name]={'labeled_slots':sum(field==name for _,field in slot_labels),
                'potential_recovery_slots':sum(field==name for _,field in recovered_slots)}
        if policy_evaluation is not None:
            summary['validation'] = policy_evaluation.summary()
            with (output/'validation-policy.json').open('x',encoding='utf-8') as handle:
                handle.write(evidence_json(validation_policy))
        summary['duration_seconds']=time.monotonic()-started
        summary['processing_seconds']={'total':sum(durations),'mean':sum(durations)/len(durations) if durations else None,
            'min':min(durations) if durations else None,'max':max(durations) if durations else None}
        cv2,np=image_libraries()
        summary['image_libraries']={'opencv':cv2.__version__,'numpy':np.__version__}
        with (output/'summary.json').open('x',encoding='utf-8') as handle: json.dump(summary,handle,indent=2,sort_keys=True,allow_nan=False)
        with (output/'configuration.json').open('x',encoding='utf-8') as handle: json.dump(asdict(profile),handle,indent=2,sort_keys=True,allow_nan=False)
        return summary
    except OSError: raise InventoryError(ErrorCode.EXPORT_FAILED) from None


def main(argv=None):
    class LocalArgumentParser(argparse.ArgumentParser):
        def error(self,message):
            self.exit(2,'Invalid OCR benchmark arguments; use --help.\n')
    parser=LocalArgumentParser(description='Local OCR evidence evaluation; no timestamp verification')
    parser.add_argument('--input-root',type=Path,required=True)
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--ground-truth',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--tesseract',default='tesseract')
    parser.add_argument('--validation-policy',type=Path,help='Optional versioned local policy; labels only score completed decisions')
    parser.add_argument('--exhaustive',action='store_true',help='Run all configured strategies within explicit limits')
    args=parser.parse_args(argv)
    try:
        profile=load_camera_profile(args.profile)
        if args.exhaustive:
            from dataclasses import replace
            if profile.recognition is None: raise ConfigurationError('Recognition settings required')
            profile=replace(profile,recognition=replace(profile.recognition,mode='exhaustive'))
        policy = None
        if args.validation_policy is not None:
            from baufortschritt.timestamps.validation.policy import load_validation_policy
            policy = load_validation_policy(args.validation_policy)
        engine=TimestampRecognizer(TesseractBackend(TesseractConfig(args.tesseract)))
        import signal
        token=CancellationToken()
        previous=signal.signal(signal.SIGINT,lambda *_: token.cancel())
        try:
            result=run_benchmark(args.input_root,profile,args.ground_truth,args.output,recognizer=engine,cancellation=token,validation_policy=policy)
        finally:
            signal.signal(signal.SIGINT,previous)
        print(json.dumps({k:result[k] for k in ['state','frames_requested','frames_processed','unreadable_images','attempts']}))
        return 0 if result['state']=='completed' else 1
    except (ConfigurationError,InventoryError):
        print('OCR benchmark failed; check authorized inputs, profile and output configuration.',file=sys.stderr)
        return 2


if __name__=='__main__': raise SystemExit(main())
