"""FR-EVT-003/006/008: archive safety, actual persistence, reuse and audit failures."""

from dataclasses import replace
import pytest

from baufortschritt.events.archive import image_bytes, read_archive, relative_name
from baufortschritt.events.cli import import_dates, diagnose, main
from baufortschritt.events.demo import create_demo
from baufortschritt.events.detectors.crane import CraneConfig, CraneDetector
from baufortschritt.events.models import EventError, digest
from baufortschritt.events.pipeline import analyze_archive
from baufortschritt.events.storage import ResultStore, read_document, write_new
from baufortschritt.ingestion.progress import CancellationToken


@pytest.fixture
def demo(tmp_path):
    root = tmp_path/'demo'
    run = create_demo(root)
    return root, run


def rerun(root, run_id='reuse', **kwargs):
    return analyze_archive(archive_root=root/'archive', frame_index=root/'archive/frame_index.csv',
        date_index=root/'reviewed-dates.csv', detector=kwargs.pop('detector', CraneDetector(CraneConfig())),
        store=ResultStore(root/'results'), run_id=run_id, project_id='synthetic-project-a',
        camera_id='synthetic-camera-a-1', source_id='synthetic-source', archive_id='synthetic-archive',
        timezone='Europe/Berlin', mode=kwargs.pop('mode', 'all'), synthetic=True, **kwargs)


def test_real_archive_provenance_daily_evidence_and_cache_reuse(demo):
    root, run = demo
    assert len(run['events']) == 1 and len(run['daily']) == 6
    assert run['metrics']['images_processed'] == 7
    assert run['metrics']['detector_executions'] == 5 and run['metrics']['cache_hits'] == 2
    assert run['events'][0]['independent_support'] == 3
    assert run['observations'][0]['time']['hour'] is None
    assert run['observations'][2]['time']['exact_timestamp'] == '2030-01-04T14:33:21+01:00'
    assert run['observations'][2]['image']['pts'] == 30
    assert ResultStore(root/'results').load('synthetic-demo') == run
    repeated = rerun(root)
    assert repeated['metrics']['detector_executions'] == 0 and repeated['metrics']['cache_hits'] == 7
    assert [o['state'] for o in repeated['observations']] == [o['state'] for o in run['observations']]
    assert str(root) not in str(run) and 'frame_000' not in str(run)


def test_configuration_image_and_visibility_cache_invalidation(demo):
    root, original = demo
    changed = rerun(root, 'config-change', detector=CraneDetector(replace(CraneConfig(), absent_ratio=.002)))
    assert changed['metrics']['detector_executions'] == 5
    image = root/'archive/images/frame_00000005.png'
    # Change an ancillary PNG byte sequence without changing decoded pixels.
    image.write_bytes(image.read_bytes()+b'synthetic-extra')
    changed = rerun(root, 'image-change')
    assert changed['metrics']['detector_executions'] == 1
    assert changed['observations'][4]['observation_id'] != original['observations'][4]['observation_id']
    dates = root/'reviewed-dates.csv'
    dates.write_text(dates.read_text().replace('synthetic-review,capture-1,true', 'synthetic-review,capture-1,false'))
    changed = rerun(root, 'visibility-change')
    assert changed['metrics']['detector_executions'] == 1
    assert changed['observations'][0]['state'] == 'UNKNOWN'


def test_sparse_and_targeted_refinement_do_not_label_unprocessed_absent(demo):
    root, _ = demo
    daily = rerun(root, 'daily', mode='daily')
    assert daily['metrics']['images_processed'] == 6
    assert daily['daily'][2]['available_count'] == 2 and daily['daily'][2]['unprocessed_count'] == 1
    weekly = rerun(root, 'weekly', mode='weekly')
    assert weekly['metrics']['images_processed'] < daily['metrics']['images_processed']
    refined = rerun(root, 'refine', start='2030-01-04', end='2030-01-05')
    assert refined['metrics']['images_requested'] == 3
    assert refined['metrics']['detector_executions'] == 0


def test_missing_corrupt_images_partial_and_cancellation_accounted(demo):
    root, _ = demo
    (root/'archive/images/frame_00000001.png').unlink()
    (root/'archive/images/frame_00000002.png').write_bytes(b'invalid-png')
    run = rerun(root)
    assert run['state'] == 'partial' and run['metrics']['images_skipped'] == 2
    assert run['observations'][0]['processed'] is False
    token = CancellationToken()
    cancelled = rerun(root, 'cancel', cancellation=token, on_progress=lambda _: token.cancel())
    assert cancelled['state'] == 'cancelled'
    assert cancelled['metrics']['images_processed']+cancelled['metrics']['images_skipped'] == 7
    assert all(o['state'] == 'UNKNOWN' for o in cancelled['observations'][1:])


@pytest.mark.parametrize('name', ['../private.png', '/tmp/image.png', 'images/../../x.png', 'C:/image.png',
    'images\\x.png', './image.png', 'images//x.png', 'images/./x.png', 'images/x\x00.png'])
def test_reject_unsafe_relative_names(name):
    with pytest.raises(EventError):
        relative_name(name)


def test_symlink_escape_is_rejected_without_processing_target(tmp_path):
    root = tmp_path/'root'; root.mkdir()
    other = tmp_path/'other'; other.mkdir()
    (other/'synthetic.png').write_bytes(b'synthetic-not-an-image')
    (root/'escape.png').symlink_to(other/'synthetic.png')
    with pytest.raises(EventError, match='image_unavailable_or_unsafe'):
        image_bytes(root, 'escape.png')


def test_exclusive_results_corrupt_cache_and_tampered_snapshot(demo):
    root, run = demo
    with pytest.raises(EventError, match='run_already_exists'):
        rerun(root, 'synthetic-demo')
    path = root/'exclusive.json'
    write_new(path, {'value': 1})
    with pytest.raises(EventError, match='result_already_exists'):
        write_new(path, {'value': 2})
    assert read_document(path) == {'value': 1}
    cache = next((root/'results/cache').glob('*.json')); cache.write_text('{')
    partial = rerun(root)
    assert partial['state'] == 'partial' and partial['metrics']['images_skipped'] >= 1
    snapshot = root/'results/runs/synthetic-demo/run.json'
    snapshot.write_text(snapshot.read_text().replace('CRANE_MAST_FIRST_VISIBLE', 'CRANE_MAST_WRONG'))
    with pytest.raises(EventError, match='malformed_or_incomplete_result'):
        ResultStore(root/'results').load(run['run_id'])


def test_manual_correction_history_preserves_original_and_revision_conflicts(demo):
    root, original = demo
    store = ResultStore(root/'results')
    eid = original['events'][0]['event_id']
    updated = store.review('synthetic-demo', expected_revision=0, reviewer='reviewer', reason='synthetic independent review',
                           action='verify', event_id=eid, confirmed_day='2030-01-04')
    assert updated['revision'] == 1 and updated['events'][0]['verification_status'] == 'verified'
    with pytest.raises(EventError, match='review_revision_conflict'):
        store.review('synthetic-demo', expected_revision=0, reviewer='reviewer', reason='stale', action='reject', event_id=eid)
    updated = store.review('synthetic-demo', expected_revision=1, reviewer='reviewer', reason='corrected independent day',
                           action='correct', event_id=eid, confirmed_day='2030-01-03')
    assert updated['events'][0]['interval_end'] == original['events'][0]['interval_end']
    assert updated['events'][0]['confirmed_day'] == '2030-01-03' and len(updated['events'][0]['history']) == 3
    manual = store.review('synthetic-demo', expected_revision=2, reviewer='reviewer', reason='operator entry', action='manual',
        event_type='WALLS_VISIBLE', description='Synthetic manual wall observation', confirmed_day='2030-01-05')
    assert manual['events'][-1]['origin'] == 'manual' and manual['events'][-1]['detector_id'] is None
    assert read_document(root/'results/runs/synthetic-demo/run.json')['events'] == original['events']
    assert store.load('synthetic-demo') == manual


def test_review_failure_and_manual_activity_are_explicit(demo, monkeypatch):
    root, run = demo
    store = ResultStore(root/'results')
    def fail_link(*_): raise OSError('synthetic disk failure')
    monkeypatch.setattr('baufortschritt.events.storage.os.link', fail_link)
    with pytest.raises(EventError, match='result_write_failed'):
        store.review('synthetic-demo', expected_revision=0, reviewer='reviewer', reason='entry', action='manual',
                     description='Synthetic work span', activity_start='2030-01-02', activity_end='2030-01-05')
    assert store.load('synthetic-demo') == run
    assert not (root/'results/runs/synthetic-demo/review.lock').exists()


def test_independent_subset_import_keeps_truth_separate_and_supports_no_hour(tmp_path):
    truth = tmp_path/'evaluation.csv'
    truth.write_text('sample_id,file,date,hour,weekday,capture_slot\na,images/a.png,01/02/2030,,,capture-a\n')
    before = truth.read_bytes()
    operational = tmp_path/'reviewed.csv'
    import_dates(truth, operational, date_format='%d/%m/%Y', timezone='Europe/Berlin', review_reference='operator-review')
    entries, _, _ = read_archive(None, operational, 'Europe/Berlin')
    assert entries[0].time.day == '2030-02-01' and entries[0].time.hour is None
    assert entries[0].visibility_reviewed is False and truth.read_bytes() == before
    with pytest.raises(FileExistsError):
        import_dates(truth, operational, date_format='%d/%m/%Y', timezone='Europe/Berlin', review_reference='operator-review')


def test_opt_in_diagnostics_preserve_originals(demo):
    root, run = demo
    before = {p.name: digest(p.read_bytes().hex()) for p in (root/'archive/images').iterdir()}
    result = diagnose(ResultStore(root/'results'), 'synthetic-demo', run['observations'][2]['image']['image_id'],
                      root/'archive', CraneConfig(), root/'diagnostics')
    assert result['diagnostic_images'] == 3
    assert before == {p.name: digest(p.read_bytes().hex()) for p in (root/'archive/images').iterdir()}


def test_cli_executable_demo_uses_actual_pipeline(tmp_path, capsys):
    assert main(['demo', '--output', str(tmp_path/'cli-demo')]) == 0
    assert '"events": 1' in capsys.readouterr().out
    assert main(['demo', '--output', str(tmp_path/'cli-demo')]) == 2


def test_synthetic_cli_reuse_and_optional_group_import(demo, tmp_path):
    root, _ = demo
    assert main(['analyze', '--archive-root', str(root/'archive'), '--frame-index', str(root/'archive/frame_index.csv'),
        '--date-index', str(root/'reviewed-dates.csv'), '--config', str(root/'detector.toml'), '--results', str(root/'results'),
        '--run-id', 'synthetic-reuse', '--project-id', 'synthetic-project-a', '--camera-id', 'synthetic-camera-a-1',
        '--source-id', 'synthetic-source', '--archive-id', 'synthetic-archive', '--timezone', 'Europe/Berlin',
        '--mode', 'all', '--synthetic']) == 0
    run = ResultStore(root/'results').load('synthetic-reuse')
    assert run['synthetic'] is True and run['metrics']['detector_executions'] == 0
    source = tmp_path/'generic.csv'
    source.write_text('sample_id,file,date,capture_slot\na,images/a.png,2030-01-01,2030-01-01T14:00\n')
    output = tmp_path/'adopted.csv'
    import_dates(source, output, date_format='%Y-%m-%d', timezone='Europe/Berlin', review_reference='review')
    entries, _, _ = read_archive(None, output, 'Europe/Berlin')
    assert entries[0].capture_group.startswith('capture-') and entries[0].time.hour is None


def test_progress_failure_preserves_partial_accounting(demo):
    root, _ = demo
    def fail(_):
        raise RuntimeError('synthetic private callback detail')
    run = rerun(root, on_progress=fail)
    assert run['state'] == 'partial' and run['failure'] == 'progress_callback_failed'
    assert run['metrics']['images_processed'] == 1 and run['metrics']['images_skipped'] == 6
    assert 'callback detail' not in str(run)


def test_pipeline_uses_public_detector_contract_without_private_config_attribute(demo):
    root, _ = demo
    real = CraneDetector(CraneConfig())
    class PublicAdapter:
        identifier = real.identifier
        version = real.version
        observation_types = real.observation_types
        event_types = real.event_types
        configuration_sha256 = real.configuration_sha256
        parameters = real.parameters
        def analyze(self, rgb, *, visibility_reviewed=False):
            return real.analyze(rgb, visibility_reviewed=visibility_reviewed)
    run = rerun(root, detector=PublicAdapter())
    assert digest(run['detector']['parameters']) == digest(real.parameters)
    assert run['events'][0]['event_type'] == real.event_types[0]


def test_unexpected_detector_failure_is_partial_and_sanitized(demo, monkeypatch):
    root, _ = demo
    detector = CraneDetector(replace(CraneConfig(), absent_ratio=.001))
    def fail(*_, **__):
        raise RuntimeError('synthetic sensitive internal detail')
    monkeypatch.setattr(detector, 'analyze', fail)
    run = rerun(root, detector=detector)
    assert run['state'] == 'partial' and run['metrics']['images_processed'] == 0
    assert run['metrics']['skip_reasons'] == {'detector_or_cache_failure': 7}
    assert 'sensitive internal' not in str(run)


def test_malformed_review_revision_is_classified(demo):
    root, run = demo
    store = ResultStore(root/'results')
    prior = read_document(root/'results/runs/synthetic-demo/run.json')
    bad = dict(revision=1, previous_sha256=digest(prior), action='unsupported')
    write_new(root/'results/runs/synthetic-demo/revision-00000001.json', bad)
    with pytest.raises(EventError, match='malformed_review_revision'):
        store.load(run['run_id'])
