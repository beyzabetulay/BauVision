"""FR-OCR-005: labels score evidence after generation, never change OCR inputs."""

import csv,json
from dataclasses import replace
import pytest

from baufortschritt.ingestion.errors import InventoryError
from baufortschritt.timestamps.benchmark import run_benchmark
from baufortschritt.timestamps.recognition import TimestampRecognizer


def write_truth(path,rows):
    with path.open('w',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=['sample_id','file','date','hour','capture_slot'])
        writer.writeheader();writer.writerows(rows)


@pytest.fixture
def evaluation(tmp_path):
    import cv2,numpy as np
    root=tmp_path/'images';root.mkdir()
    assert cv2.imwrite(str(root/'synthetic.png'),np.full((60,320,3),255,np.uint8))
    truth=tmp_path/'truth.csv'
    return root,truth


def test_ground_truth_cannot_generate_or_select_candidates(evaluation,tmp_path,ocr_profile,backend):
    root,truth=evaluation
    backend.results['hour-psm13']='17'
    row={'sample_id':'sample-one','file':'synthetic.png','date':'2026-05-08','hour':'12','capture_slot':'trusted-slot-one'}
    write_truth(truth,[row])
    first=run_benchmark(root,ocr_profile,truth,tmp_path/'first',recognizer=TimestampRecognizer(backend))
    calls1=[(image.pixels,strategy) for image,strategy in backend.calls]
    backend.calls.clear()
    write_truth(truth,[{**row,'hour':'17'}])
    second=run_benchmark(root,ocr_profile,truth,tmp_path/'second',recognizer=TimestampRecognizer(backend))
    assert calls1==[(image.pixels,strategy) for image,strategy in backend.calls]
    record1=json.loads((tmp_path/'first/evidence.jsonl').read_text())
    record2=json.loads((tmp_path/'second/evidence.jsonl').read_text())
    for record in (record1,record2):
        candidates=record['evidence']['fields'][1]['attempts']
        assert {a['candidate']['value'] for a in candidates}=={12,17}
    assert first['per_method']['hour/hour-psm8']['exact_matches']==1
    assert second['per_method']['hour/hour-psm8']['valid_but_incorrect']==1
    assert first['automatic_recognition_accuracy'] is None
    assert first['per_field']['hour']['potential_recovery_frames']==1
    assert first['unique_capture_slots']['hour']['potential_recovery_slots']==1
    assert str(root) not in (tmp_path/'first/evidence.jsonl').read_text()


def test_missing_images_stay_in_denominator_and_slots_are_unique(evaluation,tmp_path,ocr_profile,backend):
    root,truth=evaluation
    rows=[{'sample_id':'one','file':'synthetic.png','date':'2026-05-08','hour':'12','capture_slot':'slot-one'},
          {'sample_id':'two','file':'synthetic.png','date':'2026-05-08','hour':'12','capture_slot':'slot-one'},
          {'sample_id':'missing','file':'missing.png','date':'2026-05-08','hour':'12','capture_slot':'slot-two'}]
    write_truth(truth,rows)
    result=run_benchmark(root,ocr_profile,truth,tmp_path/'output',recognizer=TimestampRecognizer(backend))
    assert result['frames_processed']==2 and result['unreadable_images']==1
    assert result['per_field']['hour']['labeled_frames']==3
    assert result['per_field']['hour']['processed_labeled_frames']==2
    assert result['unique_capture_slots']['hour']=={'labeled_slots':2,'potential_recovery_slots':1}
    with pytest.raises(InventoryError): run_benchmark(root,ocr_profile,truth,tmp_path/'output')


def test_traversal_and_conflicting_ground_truth(evaluation,tmp_path,ocr_profile,backend):
    root,truth=evaluation
    row={'sample_id':'sample','file':'../outside.png','date':'2026-05-08','hour':'12','capture_slot':'slot-one'}
    write_truth(truth,[row])
    result=run_benchmark(root,ocr_profile,truth,tmp_path/'safe',recognizer=TimestampRecognizer(backend))
    assert result['unreadable_images']==1 and not backend.calls
    write_truth(truth,[row,{**row,'sample_id':'other','hour':'17'}])
    with pytest.raises(InventoryError): run_benchmark(root,ocr_profile,truth,tmp_path/'invalid')


def test_cli_argument_errors_do_not_echo_private_values(capsys):
    from baufortschritt.timestamps.benchmark import main
    with pytest.raises(SystemExit) as error: main(['--unknown=synthetic-private-value'])
    assert error.value.code==2
    assert 'synthetic-private-value' not in capsys.readouterr().err
