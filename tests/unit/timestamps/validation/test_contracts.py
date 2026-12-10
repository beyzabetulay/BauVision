"""FR-VAL-001/002: policy and exact civil-hour invariants."""

from datetime import date
from dataclasses import replace
import pytest
from baufortschritt.core.config import ConfigurationError
from baufortschritt.timestamps.validation.contracts import CivilHour
from baufortschritt.timestamps.validation.policy import ValidationPolicy, load_validation_policy


@pytest.mark.parametrize('day,hour', [(date(2028,2,29),0),(date(2000,2,29),23),(date(2026,12,31),12)])
def test_calendar_and_hour_values(day,hour):
    assert CivilHour(day,hour).hour==hour


@pytest.mark.parametrize('hour', [-1,24,True,'12',12.0])
def test_invalid_hour(hour):
    with pytest.raises(ValueError): CivilHour(date(2026,1,1),hour)


@pytest.mark.parametrize('parts', [(2026,2,29),(1900,2,29),(2026,4,31),(0,1,1)])
def test_invalid_calendar_is_not_representable(parts):
    with pytest.raises(ValueError): CivilHour(date(*parts),12)


@pytest.mark.parametrize('changes', [dict(precision='minute'),dict(version='v2'),dict(acceptance='majority'),
    dict(expected_start=date(2026,1,1)),dict(expected_start=date(2027,1,1),expected_end=date(2026,1,1)),
    dict(acceptance='provisional_consistency'),dict(max_candidates=0),dict(context_sources=True),dict(cadence_anchor_hour=24)])
def test_invalid_policy(changes):
    with pytest.raises(ConfigurationError): ValidationPolicy(**changes)


def test_policy_loading_and_digest(repository_root,tmp_path):
    policy=load_validation_policy(repository_root/'configs/profiles/synthetic-validation.toml')
    assert policy==ValidationPolicy()
    assert replace(policy,max_candidates=32).sha256!=policy.sha256
    path=tmp_path/'policy.toml'
    path.write_text('unknown = true')
    with pytest.raises(ConfigurationError): load_validation_policy(path)
