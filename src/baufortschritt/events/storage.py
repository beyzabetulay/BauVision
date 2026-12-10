"""FR-EVT-006/008: bounded local snapshots, exclusive publication and audit revisions."""

from contextlib import contextmanager
from copy import deepcopy
from dataclasses import fields
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from uuid import uuid4

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.events.archive import MAX_ROWS, relative_name
from baufortschritt.events.models import EVENT_TYPES, EventError, ObservationTime, calendar_day, canonical, digest

MAX_RESULT_BYTES = 128*1024*1024
MAX_RUNS = 1000


def child(root: Path, *parts: str):
    root = root.resolve()
    target = root.joinpath(*parts)
    if not target.resolve().is_relative_to(root) or any(root.joinpath(*parts[:n]).is_symlink() for n in range(1, len(parts)+1)):
        raise EventError('unsafe_result_reference')
    return target


def write_new(path: Path, payload):
    """Publish a complete file exclusively. Own temporary files alone are removed."""
    raw = canonical(dict(schema_version=1, payload=payload, sha256=digest(payload))).encode()
    if len(raw) > MAX_RESULT_BYTES:
        raise EventError('result_limit_exceeded')
    temporary = path.with_name('.'+path.name+'.'+uuid4().hex+'.tmp')
    try:
        with temporary.open('xb') as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        # Hard-link publication is atomic and refuses an existing destination.
        os.link(temporary, path)
    except FileExistsError:
        raise EventError('result_already_exists') from None
    except OSError:
        raise EventError('result_write_failed') from None
    finally:
        if temporary.exists():
            temporary.unlink()


def read_document(path: Path):
    try:
        with path.open('rb') as handle:
            raw = handle.read(MAX_RESULT_BYTES+1)
        if len(raw) > MAX_RESULT_BYTES:
            raise ValueError()
        envelope = json.loads(raw)
        if set(envelope) != {'schema_version', 'payload', 'sha256'} or envelope['schema_version'] != 1 or envelope['sha256'] != digest(envelope['payload']):
            raise ValueError()
        return envelope['payload']
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        raise EventError('malformed_or_incomplete_result') from None


def check_run(run):
    """Validate loaded records before exposing them through an application adapter."""
    try:
        if run['schema_version'] != 1 or run['state'] not in {'completed', 'partial', 'cancelled'}:
            raise ValueError()
        for key in ('run_id', 'project_id', 'camera_id', 'source_id', 'archive_id'):
            validate_identifier(run[key])
        observations = run['observations']
        if not isinstance(observations, list) or not 1 <= len(observations) <= MAX_ROWS:
            raise ValueError()
        images = set()
        ids = set()
        time_fields = {f.name for f in fields(ObservationTime) if f.init}
        for o in observations:
            validate_identifier(o['observation_id'])
            image = o['image']
            validate_identifier(image['image_id'])
            if o['observation_id'] in ids or image['image_id'] in images or (image['project_id'], image['camera_id'], image['source_id']) != (run['project_id'], run['camera_id'], run['source_id']):
                raise ValueError()
            ids.add(o['observation_id']); images.add(image['image_id'])
            if o['state'] not in {'PRESENT', 'ABSENT', 'UNKNOWN'} or type(o['processed']) is not bool:
                raise ValueError()
            if image['image_sha256'] is not None and not re.fullmatch('[a-f0-9]{64}', image['image_sha256']):
                raise ValueError()
            if ObservationTime(**{k: v for k, v in o['time'].items() if k in time_fields}).record() != o['time']:
                raise ValueError()
        event_ids = set()
        for e in run['events']:
            validate_identifier(e['event_id'])
            if e['event_id'] in event_ids or e['event_type'] not in EVENT_TYPES or (e['project_id'], e['camera_id']) != (run['project_id'], run['camera_id']):
                raise ValueError()
            event_ids.add(e['event_id'])
            if not set(e['evidence_images']) <= images or not set(e['supporting_observations']) <= ids or not e['history']:
                raise ValueError()
        for day in run['daily']:
            calendar_day(day['day'])
            if not set(day['image_ids']) <= images or not set(day['observation_ids']) <= ids or not set(day['event_ids']) <= event_ids:
                raise ValueError()
            if day['processed_count'] != day['present_count']+day['absent_count']+day['unknown_count'] or day['available_count'] != day['processed_count']+day['unprocessed_count']:
                raise ValueError()
        return run
    except (ValueError, KeyError, TypeError, AttributeError):
        raise EventError('malformed_or_incomplete_result') from None


class ResultStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def save(self, run, evidence):
        check_run(run)
        directory = child(self.root, 'runs', validate_identifier(run['run_id']))
        try:
            directory.parent.mkdir(parents=True, exist_ok=True)
            directory.mkdir(exist_ok=False)
        except FileExistsError:
            raise EventError('run_already_exists') from None
        except OSError:
            raise EventError('result_write_failed') from None
        # Public snapshot has no source filenames; private evidence map has safe
        # relative names only. Root authorization is supplied separately at runtime.
        write_new(directory/'evidence.json', evidence)
        write_new(directory/'run.json', run)

    def load(self, run_id):
        directory = child(self.root, 'runs', validate_identifier(run_id))
        run = check_run(read_document(child(directory, 'run.json')))
        if run['run_id'] != run_id:
            raise EventError('run_identity_mismatch')
        revision = 0
        # Append-only, strictly contiguous revisions. An interrupted/unpublished
        # temporary file is not a revision. Corrupt/gapped histories fail explicitly.
        edits = sorted(directory.glob('revision-*.json'))
        if len(edits) > 10_000:
            raise EventError('revision_limit_exceeded')
        run = deepcopy(run)
        for edit in edits:
            revision += 1
            if edit.name != f'revision-{revision:08d}.json':
                raise EventError('revision_history_gap')
            action = read_document(child(directory, edit.name))
            if not isinstance(action, dict) or action.get('revision') != revision or action.get('previous_sha256') != digest(run):
                raise EventError('revision_history_mismatch')
            self._apply(run, action)
        run['revision'] = revision
        check_run(run)
        return run

    def list_runs(self):
        directory = child(self.root, 'runs')
        if not directory.exists():
            return []
        paths = sorted(directory.iterdir())
        if len(paths) > MAX_RUNS:
            raise EventError('run_limit_exceeded')
        result = []
        for path in paths:
            if path.name.startswith('.'):
                continue
            if not (path/'run.json').is_file():
                # Incomplete writes are visible as a classified listing failure.
                raise EventError('incomplete_analysis_run')
            run = self.load(path.name)
            result.append({k: run[k] for k in ('run_id', 'project_id', 'camera_id', 'source_id', 'archive_id', 'state', 'synthetic', 'timezone', 'metrics', 'revision')})
        return result

    def evidence(self, run, image_id):
        validate_identifier(image_id)
        value = read_document(child(self.root, 'runs', run['run_id'], 'evidence.json'))
        try:
            record = value[image_id]
            relative_name(record['relative_file'])
            image = next(o['image'] for o in run['observations'] if o['image']['image_id'] == image_id)
            if record['sha256'] != image['image_sha256']:
                raise ValueError()
            return record
        except (ValueError, KeyError, TypeError, StopIteration):
            raise EventError('evidence_not_registered') from None

    @contextmanager
    def _lock(self, run_id):
        path = child(self.root, 'runs', validate_identifier(run_id), 'review.lock')
        try:
            handle = path.open('x')
        except FileExistsError:
            raise EventError('review_busy') from None
        except OSError:
            raise EventError('result_write_failed') from None
        try:
            with handle:
                yield
        finally:
            path.unlink()

    @staticmethod
    def _apply(run, record):
        if not isinstance(record, dict) or record.get('action') not in {'manual', 'verify', 'correct', 'reject'}:
            raise EventError('malformed_review_revision')
        try:
            validate_identifier(record['reviewer'])
            if not isinstance(record['reason'], str) or not record['reason'].strip() or len(record['reason']) > 1024:
                raise ValueError()
            stamp = datetime.fromisoformat(record['reviewed_at_utc'])
            if stamp.utcoffset() != timezone.utc.utcoffset(None):
                raise ValueError()
            calendar_day(record['confirmed_day'])
            if record['action'] == 'manual':
                if not isinstance(record['event'], dict):
                    raise ValueError()
            else:
                validate_identifier(record['event_id'])
        except (ValueError, KeyError, TypeError):
            raise EventError('malformed_review_revision') from None
        if record['action'] == 'manual':
            run['events'].append(record['event'])
        else:
            matches = [e for e in run['events'] if e['event_id'] == record['event_id']]
            if len(matches) != 1:
                raise EventError('event_not_found')
            event = matches[0]
            event['history'] = list(event['history'])+[record]
            event['verification_status'] = {'verify': 'verified', 'correct': 'corrected', 'reject': 'rejected'}[record['action']]
            if record['action'] != 'reject':
                event['confirmed_day'] = record['confirmed_day']
            else:
                event['confirmed_day'] = None

    def review(self, run_id, *, expected_revision, reviewer, reason, action, event_id=None,
               confirmed_day=None, event_type='MANUAL_OBSERVATION', description=None, evidence_images=(),
               activity_start=None, activity_end=None):
        from dataclasses import asdict
        from baufortschritt.events.models import ConstructionEvent
        validate_identifier(reviewer)
        if action not in {'manual', 'verify', 'correct', 'reject'} or not isinstance(reason, str) or not 1 <= len(reason.strip()) <= 1024:
            raise EventError('explicit_review_required')
        if description is not None and (not isinstance(description, str) or len(description) > 2000):
            raise EventError('invalid_manual_description')
        if event_type not in EVENT_TYPES:
            raise EventError('unsupported_manual_event_type')
        day = calendar_day(confirmed_day)
        start, end = calendar_day(activity_start), calendar_day(activity_end)
        if (start is None) != (end is None) or (start and start > end) or (action != 'manual' and start):
            raise EventError('invalid_manual_activity_interval')
        with self._lock(run_id):
            run = self.load(run_id)
            revision = run.pop('revision')
            if type(expected_revision) is not int or expected_revision != revision:
                raise EventError('review_revision_conflict')
            if not set(evidence_images) <= {o['image']['image_id'] for o in run['observations']}:
                raise EventError('evidence_not_registered')
            record = dict(action=action, reviewer=reviewer, reason=reason, reviewed_at_utc=datetime.now(timezone.utc).isoformat(),
                          revision=revision+1, previous_sha256=digest(run), confirmed_day=day)
            if action == 'manual':
                if not description or not description.strip():
                    raise EventError('manual_description_required')
                identifier = 'manual-'+uuid4().hex
                event = ConstructionEvent(identifier, run['project_id'], run['camera_id'], event_type, 'manual', None, None, None,
                    None, day, {'day': day, 'hour': None, 'precision': 'day' if day else 'unknown', 'timezone': run['timezone']} if day else None,
                    None, (), tuple(evidence_images), (), 0, 'manual_recorded', ('human_supplied_observation',),
                    ('manual_not_automatic_detection',), (record,), description=description, confirmed_day=day,
                    activity_start=start, activity_end=end)
                record['event'] = asdict(event)
            else:
                if action != 'reject' and day is None:
                    raise EventError('explicit_confirmed_day_required')
                if action == 'reject' and day is not None:
                    raise EventError('rejection_cannot_confirm_day')
                validate_identifier(event_id)
                record['event_id'] = event_id
            # Validate the resulting state before publishing an immutable revision.
            trial = deepcopy(run)
            self._apply(trial, record)
            check_run(trial)
            write_new(child(self.root, 'runs', run_id, f'revision-{revision+1:08d}.json'), record)
        return self.load(run_id)


class FeatureCache:
    def __init__(self, root):
        self.root = root

    def get(self, key):
        if not re.fullmatch('[0-9a-f]{64}', key):
            raise EventError('invalid_cache_key')
        path = child(self.root, key+'.json')
        if not path.exists():
            return None
        value = read_document(path)
        if value.get('key') != key or set(value) != {'key', 'analysis'}:
            raise EventError('cache_identity_mismatch')
        return value['analysis']

    def put(self, key, analysis):
        self.root.mkdir(parents=True, exist_ok=True)
        path = child(self.root, key+'.json')
        if path.exists():
            self.get(key)
            return
        try:
            write_new(path, dict(key=key, analysis=analysis))
        except EventError as exc:
            if exc.code != 'result_already_exists':
                raise
