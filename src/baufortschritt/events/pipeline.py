"""FR-EVT-003–006: sequential, bounded analysis of an existing image archive."""

from collections import Counter
from dataclasses import asdict
from datetime import date
from importlib.metadata import version
from pathlib import Path
import time

from baufortschritt import __version__
from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.events.aggregation import aggregate_days
from baufortschritt.events.archive import decode_image, image_bytes, read_archive
from baufortschritt.events.models import Analysis, EventError, ImageReference, Observation, ObservationState, calendar_day, digest
from baufortschritt.events.storage import FeatureCache, ResultStore
from baufortschritt.events.temporal import TemporalPolicy, infer_events
from baufortschritt.ingestion.progress import CancellationToken


def select_entries(entries, mode, start, end):
    if mode not in {'all', 'daily', 'weekly'}:
        raise EventError('invalid_analysis_mode')
    start, end = calendar_day(start), calendar_day(end)
    if start and end and start > end:
        raise EventError('invalid_analysis_interval')
    selected, reasons, used = set(), {}, set()
    for entry in entries:
        day = entry.time.day
        if (start or end) and (day is None or start and day < start or end and day > end):
            reasons[entry.frame_id] = 'outside_requested_interval' if day else 'unresolved_date_outside_selection'
            continue
        if mode == 'all' or day is None:
            selected.add(entry.frame_id)
            continue
        group = day if mode == 'daily' else date.fromisoformat(day).isocalendar()[:2]
        if group in used:
            reasons[entry.frame_id] = 'sparse_sampling_not_selected'
        else:
            selected.add(entry.frame_id)
            used.add(group)
    return selected, reasons


def analyze_archive(*, archive_root: Path, frame_index: Path | None, date_index: Path,
                    detector, store: ResultStore, run_id: str, project_id: str, camera_id: str,
                    source_id: str, archive_id: str, timezone: str, mode='daily', start=None, end=None,
                    expected_start=None, expected_end=None, synthetic=False, temporal_policy=TemporalPolicy(),
                    source_fingerprint=None, cancellation=None, on_progress=None):
    for value in (run_id, project_id, camera_id, source_id, archive_id):
        validate_identifier(value)
    if source_fingerprint is not None:
        import re
        if not re.fullmatch('[a-f0-9]{64}', source_fingerprint):
            raise EventError('invalid_source_fingerprint')
    # Refuse an existing run before any computation; never replace prior results.
    if (store.root/'runs'/run_id).exists():
        raise EventError('run_already_exists')
    token = cancellation if cancellation is not None else CancellationToken()
    entries, index_sha, dates_sha = read_archive(frame_index, date_index, timezone)
    selected, skip_reasons = select_entries(entries, mode, start, end)
    cache = FeatureCache(store.root/'cache')
    try:
        tools = {name: version(name) for name in ('numpy', 'opencv-python-headless', 'pillow', 'tzdata')}
    except ImportError:
        raise EventError('event_dependencies_unavailable') from None
    cache_context = dict(detector_id=detector.identifier, detector_version=detector.version,
                         configuration_sha256=detector.configuration_sha256, tools=tools, pixel_mode='coded-rgb-no-exif-v1')
    observations, evidence = [], {}
    metrics = dict(images_available=len(entries), images_requested=len(selected), images_processed=0,
                   detector_executions=0, cache_hits=0, images_skipped=0, detector_duration_seconds=0.0,
                   duration_seconds=0.0, average_detector_seconds=None, skip_reasons={})
    started = time.monotonic()
    state = 'completed'
    callback_failed = False
    progress_callback = on_progress
    for entry in entries:
        identifier = 'image-'+digest([project_id, camera_id, source_id, archive_id, entry.frame_id])[:40]
        image_sha = None
        width, height = entry.width, entry.height
        result = Analysis(ObservationState.UNKNOWN, {}, (), 0.0)
        processed, cache_hit = False, False
        failure = None
        if token.is_cancelled():
            failure = 'progress_callback_failed' if callback_failed else 'analysis_cancelled'
            state = 'partial' if callback_failed else 'cancelled'
        elif entry.frame_id not in selected:
            failure = skip_reasons[entry.frame_id]
        else:
            try:
                raw, image_sha = image_bytes(archive_root, entry.relative_file)
                # Visibility review materially affects absence, so belongs in key.
                key = digest(dict(cache_context, image_sha256=image_sha,
                                  visibility_reviewed=entry.visibility_reviewed))
                cached = cache.get(key)
                if cached is not None:
                    result = Analysis(ObservationState(cached['state']), cached['features'], tuple(cached['reasons']), cached['duration_seconds'])
                    width, height = cached['features']['image_dimensions']
                    cache_hit = True
                    metrics['cache_hits'] += 1
                else:
                    rgb = decode_image(raw)
                    height, width = rgb.shape[:2]
                    tick = time.monotonic()
                    metrics['detector_executions'] += 1
                    try:
                        result = detector.analyze(rgb, visibility_reviewed=entry.visibility_reviewed)
                    finally:
                        metrics['detector_duration_seconds'] += time.monotonic()-tick
                    del rgb
                    result.features['image_dimensions'] = [width, height]
                    cache.put(key, asdict(result))
                if (entry.width is not None and (width, height) != (entry.width, entry.height)):
                    raise EventError('archive_dimensions_mismatch')
                processed = True
                metrics['images_processed'] += 1
                evidence[identifier] = dict(relative_file=entry.relative_file, sha256=image_sha)
            except EventError as exc:
                failure = exc.code
                state = 'partial'
            except (ValueError, KeyError, TypeError):
                failure = 'invalid_cached_analysis'
                state = 'partial'
            except Exception:
                failure = 'detector_or_cache_failure'
                state = 'partial'
        if failure is not None:
            result = Analysis(ObservationState.UNKNOWN, {}, (failure,), 0.0)
            metrics['images_skipped'] += 1
        image = ImageReference(identifier, entry.frame_id, source_id, project_id, camera_id, index_sha,
            image_sha, width, height, entry.pts, entry.time_base_num, entry.time_base_den, entry.pts_seconds, source_fingerprint)
        observation = Observation('obs-'+digest([identifier, index_sha, image_sha, cache_context, dates_sha,
            result.state, processed, result.reasons])[:40], image, entry.time,
            result.state, processed, detector.identifier, detector.version, detector.configuration_sha256,
            result.features, result.reasons, result.duration_seconds, entry.capture_group, entry.source_order, cache_hit)
        observations.append(observation)
        if progress_callback is not None:
            try:
                progress_callback(dict(metrics, observations_accounted=len(observations), state=state))
            except Exception:
                callback_failed = True
                progress_callback = None
                token.cancel()
                state = 'partial'
    if len(detector.event_types) != 1:
        raise EventError('appearance_rule_requires_one_supported_event_type')
    events = infer_events(observations, temporal_policy, event_type=detector.event_types[0])
    daily, unresolved = aggregate_days(observations, events, expected_start=expected_start, expected_end=expected_end)
    metrics['skip_reasons'] = dict(Counter(o.reasons[0] for o in observations if not o.processed))
    metrics['duration_seconds'] = time.monotonic()-started
    if metrics['detector_executions']:
        metrics['average_detector_seconds'] = metrics['detector_duration_seconds']/metrics['detector_executions']
    run = dict(schema_version=1, run_id=run_id, project_id=project_id, camera_id=camera_id, source_id=source_id,
               archive_id=archive_id, timezone=timezone, synthetic=synthetic, state=state, engine_version=__version__,
               failure='progress_callback_failed' if callback_failed else None,
               detector=dict(cache_context, parameters=detector.parameters), temporal_policy=asdict(temporal_policy),
               archive_index_sha256=index_sha, reviewed_dates_sha256=dates_sha, mode=mode,
               requested_start=start, requested_end=end, expected_start=expected_start, expected_end=expected_end,
               metrics=metrics, observations=[o.record() for o in observations], daily=daily, events=events,
               unresolved_observations=unresolved, limitations=['automatic_candidates_not_certified_schedule',
                   'sparse_sampling_can_miss_events', 'source_order_not_inferred_from_pts'])
    store.save(run, evidence)
    return store.load(run_id)
