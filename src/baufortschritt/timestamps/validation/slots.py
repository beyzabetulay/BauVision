"""FR-VAL-005: round-trip IANA slot analysis without inventing capture instants."""

from datetime import datetime, timedelta, timezone
from importlib.metadata import version
from importlib.resources import files
from zoneinfo import ZoneInfo

from baufortschritt.core.config import CameraProfile
from baufortschritt.timestamps.validation.contracts import CaptureSlot, CivilHour, SlotOccurrence


def camera_zone(name: str) -> ZoneInfo:
    # Match profile validation: pinned tzdata, not the host timezone database.
    with files('tzdata.zoneinfo').joinpath(*name.split('/')).open('rb') as handle:
        return ZoneInfo.from_file(handle, key=name)


def capture_slot(profile: CameraProfile, civil: CivilHour) -> CaptureSlot:
    zone = camera_zone(profile.timezone)
    label = datetime(civil.day.year, civil.day.month, civil.day.day, civil.hour)
    occurrences = []
    seen = set()
    unsupported = False
    for fold in (0, 1):
        local = label.replace(tzinfo=zone, fold=fold)
        try:
            utc = local.astimezone(timezone.utc)
            restored = utc.astimezone(zone)
        except (OverflowError, ValueError):
            unsupported = True
            continue  # Date-edge slot cannot be resolved; never invent an instant.
        if restored.replace(tzinfo=None) != label or utc in seen:
            continue
        # A partial-hour offset/transition cannot identify one UTC hour slot.
        # Do not silently erase that precision limitation.
        try:
            end = (utc + timedelta(minutes=59, seconds=59)).astimezone(zone)
        except (OverflowError, ValueError):
            unsupported = True
            continue
        if utc.minute or utc.second or end.utcoffset() != restored.utcoffset():
            unsupported = True
            continue
        seen.add(utc)
        occurrences.append(SlotOccurrence(restored.fold, int(restored.utcoffset().total_seconds()), utc.date(), utc.hour))
    return CaptureSlot(profile.project_id, profile.camera_id, profile.timezone, civil,
                       tuple(occurrences), version('tzdata'),
                       'unsupported' if unsupported else ('nonexistent' if not occurrences else ('ambiguous' if len(occurrences) == 2 else 'unique')))
