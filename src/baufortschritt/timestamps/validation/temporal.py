"""FR-VAL-004: bounded observational chronology, never timestamp reconstruction."""

from collections import OrderedDict
from dataclasses import replace
from datetime import datetime

from baufortschritt.core.identifiers import SourceId
from baufortschritt.timestamps.validation.contracts import Check, CheckResult, DecisionRevision, DecisionStatus, Reason


def append_context(decision, checks, *, challenge=False):
    reasons = tuple(dict.fromkeys(decision.reasons + tuple(c.reason for c in checks if c.reason is not None)))
    status = decision.status
    if challenge and status == DecisionStatus.VALIDATED:
        status = DecisionStatus.REVIEW_REQUIRED
    revision = DecisionRevision(status, reasons, decision.selected if status == DecisionStatus.VALIDATED else None,
                                'automatic', previous_sha256=decision.sha256)
    return replace(decision, checks=decision.checks+tuple(checks), history=decision.history+(revision,),
                   ambiguity=tuple(dict.fromkeys(decision.ambiguity+tuple(c.reason for c in checks if c.result != CheckResult.PASS and c.reason is not None))))


class TemporalValidator:
    """One preceding usable observation per source/stream, capped by LRU.

    Ordering is an explicit caller assertion about camera chronology, not decoder
    PTS or presentation order. Separate sources never establish relative chronology.
    Ambiguous/conflicting/unknown observations break continuity. No future smoothing.
    """
    def __init__(self, *, ordered_sources: frozenset[str] = frozenset(), max_sources: int = 16, interval_hours: int = 1):
        if not isinstance(ordered_sources, frozenset):
            raise ValueError('Explicit immutable source-order declarations required')
        self.ordered_sources = frozenset(SourceId(s) for s in ordered_sources)
        if type(max_sources) is not int or not 1 <= max_sources <= 1024 or type(interval_hours) is not int or interval_hours < 1 or 24 % interval_hours:
            raise ValueError('Invalid temporal context limits')
        self.max_sources, self.interval_hours = max_sources, interval_hours
        self._previous = OrderedDict()

    @property
    def context_size(self):
        return len(self._previous)

    def observe(self, decision):
        frame = decision.frame
        if frame.source_id not in self.ordered_sources:
            return append_context(decision, (Check('source_chronology', CheckResult.UNKNOWN, Reason.ORDER_UNTRUSTED),))
        # Profile/fingerprint/stream changes cannot bridge chronology.
        key = (frame.source_id, frame.content, frame.project_id, frame.camera_id, frame.stream_index, decision.profile)
        prior = self._previous.pop(key, None)
        checks = []
        if prior is not None and frame.ordinal <= prior[0]:
            prior = None
            checks.append(Check('frame_order', CheckResult.FAIL, Reason.ORDER_LOCATOR))
        selected_slot = decision.selected_slot
        usable = selected_slot is not None or (decision.status != DecisionStatus.REJECTED and len(decision.assessments) == 1 and
                  decision.assessments[0].valid and len(decision.assessments[0].slot.occurrences) == 1)
        if not usable:
            checks.append(Check('temporal_context', CheckResult.UNKNOWN, Reason.CONTEXT_UNKNOWN))
            return append_context(decision, checks, challenge=bool(prior) or any(c.result == CheckResult.FAIL for c in checks))
        slot = selected_slot if selected_slot is not None else decision.assessments[0].slot
        item = slot.occurrences[0]
        # These UTC hour labels describe *slot boundaries*, not exact capture times.
        position = datetime(item.utc_day.year, item.utc_day.month, item.utc_day.day, item.utc_hour)
        if prior is not None:
            delta = (position-prior[1]).total_seconds() // 3600
            if delta < 0:
                checks.append(Check('observed_chronology', CheckResult.FAIL, Reason.NON_MONOTONIC))
            elif delta == 0:
                checks.append(Check('observed_chronology', CheckResult.PASS, Reason.REPEATED))
            elif delta > self.interval_hours:
                checks.append(Check('observed_intervals', CheckResult.UNKNOWN, Reason.GAP,
                                    int(delta), max(0,int(delta)//self.interval_hours-1)))
            else:
                checks.append(Check('observed_chronology', CheckResult.PASS))
        elif not checks:
            checks.append(Check('temporal_context', CheckResult.UNKNOWN, Reason.CONTEXT_UNKNOWN))
        # Keep the last observation, including a challenged value. No correction or
        # implicit choice of a more convenient previous timestamp takes place.
        if len(self._previous) >= self.max_sources:
            self._previous.popitem(last=False)
            checks.append(Check('context_capacity', CheckResult.UNKNOWN, Reason.CONTEXT_EVICTED))
        self._previous[key] = (frame.ordinal, position)
        return append_context(decision, checks,
                              challenge=any(c.result == CheckResult.FAIL or c.reason == Reason.GAP for c in checks))

    def clear(self):
        self._previous.clear()
