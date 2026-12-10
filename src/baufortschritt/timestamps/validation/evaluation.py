"""FR-VAL-008: evaluation-only scoring, imported by benchmark, never engine."""

from baufortschritt.timestamps.validation.contracts import DecisionStatus


class PolicyEvaluation:
    def __init__(self, rows):
        self.counts = {s.value:0 for s in DecisionStatus}
        self.counts.update(labeled_requested_frames=0,labeled_processed_frames=0,
                           accepted_labeled_frames=0,exact_accepted_frames=0,valid_wrong_accepted_frames=0)
        self._slots = {}
        for row, labels in rows:
            if {'date','hour'} <= labels.keys():
                self.counts['labeled_requested_frames'] += 1
                if row.get('capture_slot'):
                    self._slots.setdefault(row['capture_slot'],set())

    def score(self, decision, labels, capture_slot):
        # Runtime recognition AND validation have already returned. No feedback.
        self.counts[decision.status.value] += 1
        labeled = {'date','hour'} <= labels.keys()
        if labeled:
            self.counts['labeled_processed_frames'] += 1
        outcomes = self._slots.get(capture_slot) if labeled else None
        if decision.status == DecisionStatus.VALIDATED and labeled:
            self.counts['accepted_labeled_frames'] += 1
            exact = decision.selected.day == labels['date'] and decision.selected.hour == labels['hour']
            self.counts['exact_accepted_frames' if exact else 'valid_wrong_accepted_frames'] += 1
            if outcomes is not None:
                outcomes.add('exact' if exact else 'wrong')
        elif outcomes is not None:
            outcomes.add(decision.status.value)

    def summary(self):
        # A slot with any wrong automatic acceptance is wrong, even if a repeated
        # frame was correct. Review/accepted slot counts can overlap explicitly.
        slots = list(self._slots.values())
        return dict(self.counts, unique_labeled_slots=len(slots),
                    accepted_labeled_slots=sum(bool(s & {'exact','wrong'}) for s in slots),
                    exact_accepted_slots=sum('exact' in s and 'wrong' not in s for s in slots),
                    valid_wrong_accepted_slots=sum('wrong' in s for s in slots),
                    review_required_slots=sum('review_required' in s for s in slots),
                    unprocessed_slots=sum(not s for s in slots),
                    scoring_precision='local_civil_date_and_hour_only',
                    fold_accuracy=None)
