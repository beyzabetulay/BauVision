"""FR-VAL-002/003: deterministic checks; labels, confidence and PTS never select."""

import hashlib
from itertools import product
from datetime import date

from baufortschritt.core.config import CameraProfile, ConfigurationError
from baufortschritt.ingestion.models import CameraProfileReference
from baufortschritt.ingestion.progress import ProcessingState
from baufortschritt.timestamps.evidence import evidence_json
from baufortschritt.timestamps.models import AttemptStatus, FieldStatus, FrameEvidence
from baufortschritt.timestamps.recognition import parse_candidate, field_status
from baufortschritt.timestamps.validation.contracts import (
    CandidateAssessment, Check, CheckResult, CivilHour, DecisionRevision, DecisionStatus,
    ExpectedSource, Reason, ValidationDecision,
)
from baufortschritt.timestamps.validation.policy import ValidationPolicy
from baufortschritt.timestamps.validation.slots import capture_slot


def check(name, passed, reason):
    return Check(name, CheckResult.PASS if passed else CheckResult.FAIL, None if passed else reason)


class TimestampValidator:
    def __init__(self, profile: CameraProfile, policy: ValidationPolicy, source: ExpectedSource):
        if not isinstance(profile, CameraProfile) or profile.recognition is None:
            raise ConfigurationError('Validation requires a schema-2 camera profile')
        if not isinstance(policy, ValidationPolicy) or not isinstance(source, ExpectedSource):
            raise ConfigurationError('Explicit validation policy and authorized source required')
        interval = profile.capture_interval_minutes
        # A daily civil-hour lattice must tile the day. No minute precision/phase guessing.
        if interval % 60 or 1440 % interval:
            raise ConfigurationError('Unsupported capture interval for hourly validation')
        self.profile, self.policy, self.source = profile, policy, source
        self.reference = CameraProfileReference.from_profile(profile)

    def assess(self, civil: CivilHour, weekdays: tuple[str, ...] = ()) -> CandidateAssessment:
        profile, policy = self.profile, self.policy
        slot = capture_slot(profile, civil)
        checks = [check('calendar', type(civil.day) is date, Reason.INVALID_DATE),
                  check('hour', 0 <= civil.hour <= 23, Reason.INVALID_HOUR),
                  check('capture_cadence', (civil.hour-policy.cadence_anchor_hour) % (profile.capture_interval_minutes//60) == 0,
                        Reason.OFF_CADENCE)]
        in_range = policy.expected_start is None or policy.expected_start <= civil.day <= policy.expected_end
        checks.append(check('expected_date_range', in_range, Reason.DATE_RANGE))
        if len(weekdays) == 1:
            expected = profile.recognition.weekday_tokens[civil.day.weekday()]
            checks.append(check('independent_weekday', weekdays[0] == expected, Reason.WEEKDAY_MISMATCH))
        else:
            checks.append(Check('independent_weekday', CheckResult.UNKNOWN,
                                Reason.CONFLICT if weekdays else Reason.WEEKDAY_MISSING))
        checks.append(check('local_hour_exists', slot.resolution != 'nonexistent', Reason.DST_NONEXISTENT))
        checks.append(check('supported_zone_transition', slot.resolution != 'unsupported', Reason.ZONE_TRANSITION))
        checks.append(Check('local_hour_occurrence', CheckResult.UNKNOWN if len(slot.occurrences) == 2 else CheckResult.PASS,
                            Reason.DST_AMBIGUOUS if len(slot.occurrences) == 2 else None))
        return CandidateAssessment(civil, tuple(checks), slot)

    def _recipe_matches(self, evidence):
        groups = {g.field:g for g in self.profile.recognition.fields}
        for field in evidence.fields:
            group = groups.get(field.field)
            if group is None:
                return False
            strategies = {s.name:s for s in group.strategies}
            if len({a.strategy.name for a in field.attempts}) != len(field.attempts):
                return False
            expected_status = field_status(field.attempts, field.status == FieldStatus.INCOMPLETE)
            if field.status != expected_status:
                return False
            for attempt in field.attempts:
                if attempt.roi != getattr(self.profile, field.field+'_region') or strategies.get(attempt.strategy.name) != attempt.strategy:
                    return False
                if attempt.response is not None and attempt.status not in {AttemptStatus.ERROR, AttemptStatus.CANCELLED}:
                    parsed = parse_candidate(field.field, attempt.response.raw_text, self.profile)
                    status = AttemptStatus.PARSED if parsed else (AttemptStatus.EMPTY if not attempt.response.raw_text.strip() else AttemptStatus.MALFORMED)
                    if attempt.candidate != parsed or attempt.status != status:
                        return False
        return True

    def validate(self, evidence: FrameEvidence) -> ValidationDecision:
        if not isinstance(evidence, FrameEvidence):
            raise ValueError('Recognition evidence required')
        if sum(len(f.attempts) for f in evidence.fields) > self.profile.recognition.limits.max_attempts:
            return self._decision(evidence, (), (), DecisionStatus.REVIEW_REQUIRED, [Reason.CANDIDATE_LIMIT])
        checks = [check('profile_binding', evidence.profile == self.reference and (self.source.profile is None or self.source.profile == self.reference), Reason.PROFILE_MISMATCH),
                  check('source_binding', self.source.matches(evidence.provenance) and
                        (self.source.frame.project_id,self.source.frame.camera_id) == (self.profile.project_id,self.profile.camera_id), Reason.SOURCE_MISMATCH),
                  check('recognition_recipe', self._recipe_matches(evidence), Reason.EVIDENCE_MISMATCH),
                  Check('precision', CheckResult.PASS), Check('capture_interval_configuration', CheckResult.PASS)]
        fields = {f.field:f for f in evidence.fields}
        values = {name:tuple(c.value for c in fields[name].candidates) if name in fields else ()
                  for name in ('date','hour','weekday')}
        reasons = [c.reason for c in checks if c.result == CheckResult.FAIL]
        if reasons:
            return self._decision(evidence, (), checks, DecisionStatus.REJECTED, reasons)
        clean = evidence.state == ProcessingState.COMPLETED and all(
            name in fields and fields[name].status != FieldStatus.INCOMPLETE and
            len(fields[name].attempts) >= self.profile.recognition.minimum_attempts and
            all(a.status == AttemptStatus.PARSED for a in fields[name].attempts)
            for name in (g.field for g in self.profile.recognition.fields))
        checks.append(check('complete_recognition', clean, Reason.INCOMPLETE))
        if not clean:
            reasons.append(Reason.INCOMPLETE)
        conflicts = any(len(v) > 1 for v in values.values())
        if conflicts:
            reasons.append(Reason.CONFLICT)
        if not values['date'] or not values['hour']:
            reasons.append(Reason.MISSING_FIELDS)
            state = DecisionStatus.UNRECOGNIZED if not values['date'] and not values['hour'] else DecisionStatus.REVIEW_REQUIRED
            return self._decision(evidence, (), checks, state, reasons)
        combinations = len(values['date'])*len(values['hour'])
        if combinations > self.policy.max_candidates:
            return self._decision(evidence, (), checks, DecisionStatus.REVIEW_REQUIRED, reasons+[Reason.CANDIDATE_LIMIT])
        assessments = tuple(self.assess(CivilHour(day,hour), values['weekday'])
                            for day,hour in product(sorted(values['date']),sorted(values['hour'])))
        for item in assessments:
            reasons.extend(c.reason for c in item.checks if c.result != CheckResult.PASS and c.reason is not None)
        valid = tuple(a for a in assessments if a.valid)
        if not valid:
            return self._decision(evidence, assessments, checks, DecisionStatus.REJECTED, reasons)
        unique = len(assessments) == 1
        proposed = valid[0].candidate if unique else None
        # Calendar/range/weekday/cadence/zone are necessary plausibility checks, not truth.
        # Explicit opt-in; weekday corroborates date only. No majority/confidence ranking.
        accept = (self.policy.acceptance == 'provisional_consistency' and clean and unique and not conflicts
                  and len(values['weekday']) == 1 and len(valid[0].slot.occurrences) == 1)
        status = DecisionStatus.VALIDATED if accept else DecisionStatus.REVIEW_REQUIRED
        reasons.append(Reason.PROVISIONAL if accept else Reason.POLICY_REVIEW)
        return self._decision(evidence, assessments, checks, status, reasons, proposed)

    def _decision(self, evidence, assessments, checks, status, reasons, proposed=None):
        reasons = tuple(dict.fromkeys(reasons))
        ambiguity = tuple(r for r in reasons if r in {Reason.CONFLICT, Reason.DST_AMBIGUOUS, Reason.MISSING_FIELDS, Reason.INCOMPLETE, Reason.CANDIDATE_LIMIT})
        revision = DecisionRevision(status, reasons, proposed if status == DecisionStatus.VALIDATED else None, 'automatic')
        return ValidationDecision(evidence, hashlib.sha256(evidence_json(evidence).encode()).hexdigest(),
                                  self.policy.version, self.policy.sha256, tuple(assessments), tuple(checks),
                                  (revision,), proposed, ambiguity)
