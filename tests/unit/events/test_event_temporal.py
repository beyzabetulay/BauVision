"""FR-EVT-004/005: candidate intervals, independence and daily conflicts."""

from dataclasses import replace
import pytest

from baufortschritt.events.aggregation import aggregate_days
from baufortschritt.events.models import ImageReference, Observation, ObservationState, ObservationTime
from baufortschritt.events.temporal import infer_events


def observation(number, day, state, *, group=None, hour=None, sha=None, order=None):
    image = ImageReference(f'image-{number}', str(number), 'source', 'project', 'camera', 'a'*64,
                           sha or f'{number:064x}', 240, 180, pts=number)
    time = ObservationTime('Europe/Berlin', day, hour, origin='reviewed_mapping' if day else 'unknown', review_reference='review')
    return Observation(f'obs-{number}', image, time, ObservationState(state), True, 'crane', '1', 'b'*64, {}, (), 0., group, order)


def test_appearance_unknown_and_support_preserve_interval():
    obs = [observation(1, '2030-01-01', 'ABSENT'), observation(2, '2030-01-02', 'UNKNOWN'),
           observation(3, '2030-01-04', 'PRESENT'), observation(4, '2030-01-05', 'PRESENT')]
    event, = infer_events(obs)
    assert (event['interval_start'], event['interval_end']) == ('2030-01-01', '2030-01-04')
    assert event['independent_support'] == 2 and event['unknown_observations'] == ('obs-2',)
    assert event['verification_status'] == 'review_required' and event['confirmed_day'] is None
    assert 'observation_gap' in event['reasons']
    assert event['activity_start'] is None and event['activity_end'] is None


def test_duplicates_grouped_frames_and_relabelled_copy_do_not_inflate_support():
    obs = [observation(1, '2030-01-01', 'PRESENT', group='capture-a'),
           observation(2, '2030-01-01', 'PRESENT', group='capture-a'),
           observation(3, '2030-01-02', 'PRESENT', group='capture-b', sha=f'{1:064x}')]
    event, = infer_events(obs)
    assert event['independent_support'] == 1
    assert 'persistence_insufficient' in event['reasons']
    assert event['interval_start'] is None


def test_date_only_conflict_and_no_fabricated_order_or_removal():
    obs = [observation(1, '2030-01-01', 'ABSENT'), observation(2, '2030-01-01', 'PRESENT'),
           observation(3, '2030-01-02', 'ABSENT')]
    event, = infer_events(obs)
    assert event['last_known_absent'] is None
    assert 'later_absence_conflicts_no_removal_inferred' in event['reasons']
    daily, unresolved = aggregate_days(obs, [event])
    assert daily[0]['summary'] == 'conflict' and daily[0]['available_count'] == 2
    assert not unresolved
    assert obs[0].time.hour is None and obs[0].time.exact_timestamp is None


def test_hours_or_explicit_source_order_allow_intraday_interval():
    obs = [observation(1, '2030-01-01', 'ABSENT', hour=9), observation(2, '2030-01-01', 'PRESENT', hour=14)]
    event, = infer_events(obs)
    assert event['last_known_absent']['hour'] == 9 and event['first_observed']['hour'] == 14
    obs = [replace(o, time=replace(o.time, hour=None), source_order=i) for i, o in enumerate(obs)]
    assert infer_events(obs)[0]['last_known_absent'] is not None


def test_unresolved_dates_and_unknowns_remain_explicit():
    obs = [observation(1, None, 'UNKNOWN'), observation(2, None, 'PRESENT')]
    event, = infer_events(obs)
    assert event['interval_start'] is None and event['interval_end'] is None
    assert event['independent_support'] == 0
    daily, unresolved = aggregate_days(obs, [event])
    assert daily == [] and unresolved == ['obs-1', 'obs-2']


def test_only_configured_expected_dates_can_be_missing():
    obs = [observation(1, '2030-01-01', 'UNKNOWN')]
    assert len(aggregate_days(obs, [])[0]) == 1
    days, _ = aggregate_days(obs, [], expected_start='2030-01-01', expected_end='2030-01-03')
    assert days[1]['summary'] == 'missing' and days[1]['available_count'] == 0
    with pytest.raises(ValueError):
        aggregate_days(obs, [], expected_start='2030-01-01')


def test_mixed_camera_observations_are_rejected():
    a = observation(1, '2030-01-01', 'PRESENT')
    with pytest.raises(ValueError):
        infer_events([a, replace(a, image=replace(a.image, camera_id='other'))])


def test_non_monotonic_asserted_order_and_incompatible_capture_groups():
    obs = [observation(1, '2030-01-02', 'PRESENT', group='a', order=1),
           observation(2, '2030-01-01', 'PRESENT', group='a', order=2)]
    event, = infer_events(obs)
    assert 'non_monotonic_source_observations' in event['reasons']
    assert 'capture_group_time_conflict' in event['reasons']
    assert event['independent_support'] == 0


def test_undated_positive_prevents_false_bounded_first_appearance():
    obs = [observation(1, None, 'PRESENT', order=1),
           observation(2, '2030-01-02', 'ABSENT', order=2),
           observation(3, '2030-01-03', 'PRESENT', order=3)]
    event, = infer_events(obs)
    assert event['interval_start'] is None
    assert 'absence_boundary_order_uncertain' in event['reasons']


def test_partial_hour_precision_does_not_conflict_with_same_reviewed_capture():
    obs = [observation(1, '2030-01-01', 'PRESENT', group='same'),
           observation(2, '2030-01-01', 'PRESENT', group='same', hour=14)]
    event, = infer_events(obs)
    assert 'capture_group_time_conflict' not in event['reasons']
    assert event['independent_support'] == 1
