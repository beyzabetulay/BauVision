"""FR-VAL-008: labels score returned decisions, never select candidates."""
from dataclasses import replace
from datetime import date
import json
from baufortschritt.timestamps.validation.evaluation import PolicyEvaluation
from baufortschritt.timestamps.validation.policy import ValidationPolicy
from baufortschritt.timestamps.benchmark import run_benchmark


def test_event_scoring_does_not_inflate_repeated_frame_accuracy(validation_fixture):
    *_,evidence,validator=validation_fixture
    policy=ValidationPolicy(acceptance='provisional_consistency',expected_start=date(2026,1,1),expected_end=date(2026,12,31))
    decision=validator(policy).validate(evidence())
    labels={'date':date(2026,5,8),'hour':12}
    scoring=PolicyEvaluation([({'capture_slot':'event'},labels)]*3+[({'capture_slot':'unreadable'},labels)])
    scoring.score(decision,labels,'event'); scoring.score(decision,labels,'event')
    scoring.score(decision,dict(labels,hour=17),'event')
    summary=scoring.summary()
    assert summary['labeled_requested_frames']==4 and summary['labeled_processed_frames']==3
    assert summary['exact_accepted_frames']==2 and summary['valid_wrong_accepted_frames']==1
    assert summary['unique_labeled_slots']==2 and summary['accepted_labeled_slots']==1
    assert summary['exact_accepted_slots']==0 and summary['valid_wrong_accepted_slots']==1
    assert summary['unprocessed_slots']==1 and summary['fold_accuracy'] is None


def test_benchmark_truth_changes_neither_runtime_calls_nor_decisions(validation_fixture,tmp_path,monkeypatch):
    import baufortschritt.timestamps.benchmark as module
    profile,frame,backend,make_evidence,_=validation_fixture
    monkeypatch.setattr(module,'load_evaluation_frame',lambda *args:frame)
    class Engine:
        def recognize(self,*args,**kwargs): return make_evidence()
    policy=ValidationPolicy(acceptance='provisional_consistency',expected_start=date(2026,1,1),expected_end=date(2026,12,31))
    records=[]; summaries=[]; calls=[]
    for i,hour in enumerate(['12','17']):
        truth=tmp_path/f'truth-{i}.csv'
        truth.write_text(f'sample_id,file,date,hour,capture_slot\nsynthetic-one,synthetic.png,2026-05-08,{hour},event-one\n')
        output=tmp_path/f'out-{i}'
        summaries.append(run_benchmark(tmp_path,profile,truth,output,recognizer=Engine(),validation_policy=policy))
        records.append(json.loads((output/'decisions.jsonl').read_text())['decision'])
        calls.append(tuple(backend.calls)); backend.calls.clear()
    assert records[0]['history']==records[1]['history']
    assert records[0]['assessments']==records[1]['assessments']
    assert calls[0]==calls[1]
    assert summaries[0]['validation']['exact_accepted_frames']==1
    assert summaries[1]['validation']['valid_wrong_accepted_frames']==1
    assert summaries[0]['automatic_recognition_accuracy'] is None
    assert summaries[0]['selection_policy']=='conservative-v1'
