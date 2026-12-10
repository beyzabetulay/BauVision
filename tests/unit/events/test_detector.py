"""FR-EVT-001/002: real synthetic pixel analysis, configured visibility and precision."""

from dataclasses import replace
import pytest

from baufortschritt.events.detectors.crane import CraneConfig, CraneDetector, load_crane_config
from baufortschritt.events.models import EventError, ObservationTime


def synthetic_image(kind='absent'):
    import numpy as np
    y, x = np.indices((180, 240))
    image = np.repeat((120+((x//12+y//12) % 2)*60).astype(np.uint8)[:, :, None], 3, axis=2)
    if kind == 'present':
        image[22:158, 85:91] = (230, 15, 20)
    if kind == 'red-object':
        image[80:90, 75:100] = (230, 15, 20)
    if kind == 'low':
        image[:] = 12
    return image


@pytest.mark.parametrize('kind,reviewed,state', [
    ('present', False, 'PRESENT'), ('absent', False, 'UNKNOWN'), ('absent', True, 'ABSENT'),
    ('low', True, 'UNKNOWN'), ('red-object', True, 'UNKNOWN'),
])
def test_actual_hsv_features_and_safe_negative(kind, reviewed, state):
    result = CraneDetector(CraneConfig()).analyze(synthetic_image(kind), visibility_reviewed=reviewed)
    assert result.state == state
    assert 0 <= result.features['red_ratio'] <= 1
    assert result.duration_seconds >= 0


def test_rgb_channels_roi_thresholds_and_masters_unchanged():
    image = synthetic_image('present')
    original = image.copy()
    assert CraneDetector(CraneConfig()).analyze(image).state == 'PRESENT'
    assert (image == original).all()
    assert CraneDetector(replace(CraneConfig(), roi=(.6, .1, .9, .9))).analyze(image).state == 'UNKNOWN'
    assert CraneDetector(replace(CraneConfig(), present_ratio=.9)).analyze(image).state == 'UNKNOWN'
    assert CraneDetector(CraneConfig()).analyze(image[:, :, ::-1].copy()).state == 'UNKNOWN'


def test_bright_low_contrast_is_not_reliable_visibility():
    image = synthetic_image('absent'); image[:] = 180
    assert CraneDetector(CraneConfig()).analyze(image, visibility_reviewed=True).state == 'UNKNOWN'
    with pytest.raises(EventError, match='invalid_visibility_review'):
        CraneDetector(CraneConfig()).analyze(image, visibility_reviewed='false')


@pytest.mark.parametrize('changes', [dict(roi=(0, 0, 2, 1)), dict(roi=(0, 0, 0, 1)),
    dict(hue_high=(170, 180)), dict(present_ratio=.001), dict(bands=2), dict(band_ratio=float('nan')),
    dict(saturation=(255, 100)), dict(median_min=250), dict(present_bands=True)])
def test_invalid_configuration(changes):
    with pytest.raises(EventError):
        replace(CraneConfig(), **changes)


def test_example_config_and_digest():
    from pathlib import Path
    assert load_crane_config(Path('configs/events/synthetic-crane.toml')) == CraneConfig()
    assert replace(CraneConfig(), absent_ratio=.002).sha256 != CraneConfig().sha256


@pytest.mark.parametrize('day,hour,exact,resolution,precision', [
    ('2030-01-01', None, None, 'unavailable', 'day'),
    ('2026-10-25', 2, None, 'ambiguous', 'hour'),
    ('2026-03-29', 2, None, 'nonexistent', 'hour'),
    ('2026-10-25', 2, '2026-10-25T02:33:21+01:00', 'exact_offset_supplied', 'exact'),
    ('2026-03-29', None, '2026-03-29T03:33:21+02:00', 'exact_offset_supplied', 'exact'),
])
def test_daily_optional_hour_and_exact_nonzero_minutes(day, hour, exact, resolution, precision):
    time = ObservationTime('Europe/Berlin', day, hour, exact, 'reviewed_mapping', 'review-1')
    assert time.hour_resolution == resolution and time.precision == precision
    assert time.exact_timestamp == exact


@pytest.mark.parametrize('kwargs', [dict(day='2026-02-29'), dict(day='2030-01-01', hour=24),
    dict(hour=3), dict(day='2026-03-29', hour=2, exact_timestamp='2026-03-29T02:33:00+01:00'),
    dict(day='2030-01-01', exact_timestamp='2030-01-01T14:33:00')])
def test_invalid_time_is_explicit(kwargs):
    with pytest.raises(EventError):
        ObservationTime('Europe/Berlin', origin='reviewed_mapping', review_reference='review-1', **kwargs)


def test_unknown_date_keeps_unresolved_candidate_separate():
    time = ObservationTime('Europe/Berlin', unresolved_candidate='unverified-date-text')
    assert time.day is None and time.hour is None and time.precision == 'unknown'
