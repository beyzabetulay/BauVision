"""FR-EVT-005: daily counts preserve unprocessed images and intra-day conflicts."""

from collections import defaultdict
from datetime import date, timedelta

from baufortschritt.events.models import EventError, calendar_day


def aggregate_days(observations, events, *, expected_start=None, expected_end=None):
    if (expected_start is None) != (expected_end is None):
        raise EventError('both_expected_bounds_required')
    groups = defaultdict(list)
    unresolved = []
    for item in observations:
        if item.time.day is None:
            unresolved.append(item.observation_id)
        else:
            groups[item.time.day].append(item)
    if expected_start is not None:
        start = date.fromisoformat(calendar_day(expected_start))
        end = date.fromisoformat(calendar_day(expected_end))
        if not 0 <= (end-start).days <= 3660:
            raise EventError('invalid_expected_date_range')
        day = start
        while day <= end:
            groups.setdefault(day.isoformat(), [])
            day += timedelta(days=1)
    summaries = []
    for day, items in sorted(groups.items()):
        counts = {state: sum(o.processed and o.state == state for o in items) for state in ('PRESENT', 'ABSENT', 'UNKNOWN')}
        processed = sum(o.processed for o in items)
        summary = ('conflict' if counts['PRESENT'] and counts['ABSENT'] else 'present' if counts['PRESENT'] else
                   'absent' if counts['ABSENT'] else 'unknown' if processed else 'not_evaluated' if items else 'missing')
        summaries.append(dict(day=day, available_count=len(items), processed_count=processed,
            present_count=counts['PRESENT'], absent_count=counts['ABSENT'], unknown_count=counts['UNKNOWN'],
            unprocessed_count=len(items)-processed, summary=summary, expected=expected_start is not None and expected_start <= day <= expected_end,
            image_ids=[o.image.image_id for o in items], observation_ids=[o.observation_id for o in items],
            event_ids=[e['event_id'] for e in events if e['interval_end'] == day]))
    return summaries, unresolved
