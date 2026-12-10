"""FR-EVT-004: appearance intervals and persistence, never installation/removal."""

from dataclasses import asdict, dataclass

from baufortschritt.events.models import EVENT_TYPES, ConstructionEvent, EventError, ObservationState, digest


@dataclass(frozen=True)
class TemporalPolicy:
    version: str = 'appearance-v1'
    minimum_independent_support: int = 2
    max_evidence: int = 256

    def __post_init__(self):
        if self.version != 'appearance-v1' or type(self.minimum_independent_support) is not int or not 1 <= self.minimum_independent_support <= 64 or type(self.max_evidence) is not int or not 8 <= self.max_evidence <= 1024:
            raise EventError('invalid_temporal_policy')


def earlier(a, b):
    """Strictly earlier only with reliable civil date/hour or asserted source order."""
    if a.time.day and b.time.day:
        if a.time.day != b.time.day:
            return a.time.day < b.time.day
        if a.time.exact_timestamp and b.time.exact_timestamp:
            from datetime import datetime
            return datetime.fromisoformat(a.time.exact_timestamp) < datetime.fromisoformat(b.time.exact_timestamp)
        if a.time.hour is not None and b.time.hour is not None and a.time.hour_resolution == b.time.hour_resolution == 'unique' and a.time.hour != b.time.hour:
            return a.time.hour < b.time.hour
    return (a.image.source_id == b.image.source_id and a.source_order is not None
            and b.source_order is not None and a.source_order < b.source_order)


def observation_order(observation):
    # Display/iteration order only. earlier() separately establishes chronology.
    return (observation.time.day or '9999-12-31', observation.time.hour if observation.time.hour is not None else -1,
            observation.source_order if observation.source_order is not None else -1, observation.observation_id)


def infer_events(observations, policy=TemporalPolicy(), *, event_type='CRANE_MAST_FIRST_VISIBLE'):
    if event_type not in EVENT_TYPES:
        raise EventError('unsupported_appearance_event_type')
    if not observations:
        return []
    scopes = {(o.image.project_id, o.image.camera_id, o.detector_id, o.detector_version, o.configuration_sha256) for o in observations}
    if len(scopes) != 1:
        raise EventError('mixed_observation_scope')
    positive = sorted((o for o in observations if o.processed and o.state == ObservationState.PRESENT), key=observation_order)
    if not positive:
        return []
    # If chronological precedence cannot be established among positives, the
    # representative is an indexed observation, not a proven first in real time.
    first = positive[0]
    reasons = ['appearance_not_installation_or_completion']
    ordered = {}
    capture_times = {}
    for item in observations:
        if item.source_order is not None:
            ordered.setdefault(item.image.source_id, []).append(item)
        if item.capture_group and item.time.day:
            capture_times.setdefault(item.capture_group, set()).add((item.time.day, item.time.hour))
    conflicted_groups = {group for group, times in capture_times.items()
                         if len({day for day, _ in times}) > 1 or len({hour for _, hour in times if hour is not None}) > 1}
    if conflicted_groups:
        reasons.append('capture_group_time_conflict')
    for items in ordered.values():
        items.sort(key=lambda item: item.source_order)
        if len({item.source_order for item in items}) != len(items) or any(
                a.time.day and b.time.day and a.time.day > b.time.day for a, b in zip(items, items[1:])):
            reasons.append('non_monotonic_source_observations')
            break
    if any(not earlier(first, other) for other in positive[1:]):
        reasons.append('first_presence_order_uncertain')
    absent = [o for o in observations if o.processed and o.state == ObservationState.ABSENT and earlier(o, first)]
    last_absent = max(absent, key=observation_order) if absent else None
    if last_absent is not None and any(not earlier(last_absent, item) for item in positive):
        # An undated/otherwise unordered positive may already precede this
        # absence. Preserve it; do not claim a bounded first-appearance interval.
        last_absent = None
        reasons.append('absence_boundary_order_uncertain')
    if last_absent is None:
        reasons.append('already_visible_or_left_boundary_unknown')
    support = []
    hashes = set()
    groups = set()
    uncertain = False
    for item in positive:
        # Same encoded image cannot provide new independent support, even when
        # relabeled as another day/group or copied to another file/source.
        if item.image.image_sha256 in hashes:
            continue
        hashes.add(item.image.image_sha256)
        if item.capture_group in conflicted_groups:
            uncertain = True
            continue
        group = ('reviewed_group', item.capture_group) if item.capture_group else (
            ('exact', item.time.exact_timestamp) if item.time.exact_timestamp else
            ('hour', item.time.day, item.time.hour) if item.time.day and item.time.hour is not None and item.time.hour_resolution == 'unique' else
            ('day', item.time.day) if item.time.day else None)
        if group is None:
            uncertain = True
            continue
        if group in groups:
            continue
        groups.add(group)
        support.append(item)
    if uncertain:
        reasons.append('capture_independence_unknown')
    if len(support) < policy.minimum_independent_support:
        reasons.append('persistence_insufficient')
    if first.time.day is None:
        reasons.append('observation_date_unresolved')
    unknown = [o for o in observations if not o.processed or o.state == ObservationState.UNKNOWN]
    if unknown:
        reasons.append('unknown_observations_preserved')
    if any(o.processed and o.state == ObservationState.ABSENT and earlier(first, o) for o in observations):
        reasons.append('later_absence_conflicts_no_removal_inferred')
    if last_absent and first.time.day and last_absent.time.day:
        from datetime import date
        if (date.fromisoformat(first.time.day)-date.fromisoformat(last_absent.time.day)).days > 1:
            reasons.append('observation_gap')
    if len(positive)+len(unknown) > policy.max_evidence:
        reasons.append('event_evidence_truncated_see_run_observations')
    evidence = ([last_absent] if last_absent else []) + positive[:policy.max_evidence]
    project, camera, detector, version, config = next(iter(scopes))
    event_id = 'event-'+digest([project, camera, detector, version, config, first.observation_id, asdict(policy), event_type])[:40]
    event = ConstructionEvent(event_id, project, camera, event_type, 'automatic', detector, version, config,
        last_absent.time.day if last_absent else None, first.time.day, first.time.record(),
        last_absent.time.record() if last_absent else None, tuple(o.observation_id for o in positive[:policy.max_evidence]),
        tuple(dict.fromkeys(o.image.image_id for o in evidence)), tuple(o.observation_id for o in unknown[:policy.max_evidence]),
        len(support), 'review_required', tuple(reasons),
        ('camera_specific_provisional_method', 'visibility_and_occlusion_limitations', 'sparse_sampling_can_miss_events'),
        ({'origin': 'automatic', 'method': policy.version, 'status': 'review_required', 'policy': asdict(policy)},))
    return [asdict(event)]
