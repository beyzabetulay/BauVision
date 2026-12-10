"""User-operated local CLI. No network, OCR requirement, video extraction or jobs."""

import argparse
import csv
import hashlib
from dataclasses import asdict
import json
from pathlib import Path
import signal

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.events.archive import csv_rows, image_bytes, relative_name
from baufortschritt.events.detectors.crane import CraneDetector, load_crane_config
from baufortschritt.events.models import EventError, ObservationTime
from baufortschritt.events.pipeline import analyze_archive
from baufortschritt.events.storage import ResultStore, write_new
from baufortschritt.events.temporal import TemporalPolicy
from baufortschritt.ingestion.progress import CancellationToken


def import_dates(source, output, *, date_format, timezone, review_reference):
    """Explicit operator adoption of reviewed labels; not a runtime truth file."""
    from datetime import datetime
    validate_identifier(review_reference)
    if date_format not in {'%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d.%m.%Y'}:
        raise EventError('unsupported_date_format')
    rows, _ = csv_rows(source)
    adopted = []
    for row in rows:
        if not {'sample_id', 'file'} <= row.keys() or set(row)-{'sample_id', 'file', 'date', 'hour', 'weekday', 'capture_slot'}:
            raise EventError('invalid_import_columns')
        name = relative_name(row['file'])
        try:
            day = datetime.strptime(row['date'], date_format).date().isoformat() if row.get('date') else None
            hour = int(row['hour']) if row.get('hour') else None
        except ValueError:
            raise EventError('invalid_import_date') from None
        ObservationTime(timezone, day, hour, origin='reviewed_mapping' if day else 'unknown', review_reference=review_reference)
        group = row.get('capture_slot') or ''
        if group:
            if len(group) > 128 or any(ord(c) < 32 for c in group):
                raise EventError('invalid_capture_group')
            group = 'capture-'+hashlib.sha256(group.encode()).hexdigest()[:40]
        adopted.append([name, day or '', '' if hour is None else hour, review_reference, group, ''])
    # Exclusive: evaluation inputs remain untouched; new operational mapping is
    # deliberately separate. Weekday labels are not runtime detector evidence.
    with output.open('x', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(['image_ref', 'date', 'hour', 'review_reference', 'capture_group', 'visibility_reviewed'])
        writer.writerows(adopted)
    return dict(imported=len(adopted), adopted_as='reviewed_operational_date_mapping')


def diagnose(store, run_id, image_id, archive_root, config, output):
    import cv2
    from baufortschritt.events.archive import decode_image
    run = store.load(run_id)
    reference = store.evidence(run, image_id)
    raw, sha = image_bytes(archive_root, reference['relative_file'])
    detector = CraneDetector(config)
    if sha != reference['sha256'] or detector.configuration_sha256 != run['detector']['configuration_sha256']:
        raise EventError('diagnostic_identity_mismatch')
    rgb = decode_image(raw)
    features, mask = detector.measure(rgb)
    x1, y1, x2, y2 = features['roi_pixels']
    overlay = rgb.copy()
    cv2.rectangle(overlay, (x1, y1), (x2-1, y2-1), (255, 160, 0), 2)
    crop = rgb[y1:y2, x1:x2].copy()
    crop[mask > 0] = (255, 255, 0)
    for band in range(1, config.bands):
        y = round(band*crop.shape[0]/config.bands)
        cv2.line(crop, (0, y), (crop.shape[1]-1, y), (0, 130, 255), 1)
    output.mkdir(parents=True, exist_ok=False)
    total = 0
    for name, pixels, is_mask in [('roi-overlay.png', overlay, False), ('red-mask.png', mask, True), ('band-support.png', crop, False)]:
        ok, encoded = cv2.imencode('.png', pixels if is_mask else cv2.cvtColor(pixels, cv2.COLOR_RGB2BGR))
        if not ok:
            raise EventError('diagnostic_encoding_failed')
        with (output/name).open('xb') as stream:
            stream.write(encoded.tobytes())
        total += len(encoded)
    observation = next(o for o in run['observations'] if o['image']['image_id'] == image_id)
    write_new(output/'features.json', dict(image_id=image_id, image_sha256=sha, features=features,
        original_observation=observation, configuration=asdict(config), note='diagnostic_only_master_unchanged'))
    return dict(diagnostic_images=3, diagnostic_image_bytes=total)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    demo = sub.add_parser('demo'); demo.add_argument('--output', type=Path, required=True)
    adopt = sub.add_parser('import-dates')
    adopt.add_argument('--input', type=Path, required=True); adopt.add_argument('--output', type=Path, required=True)
    adopt.add_argument('--date-format', default='%Y-%m-%d'); adopt.add_argument('--timezone', required=True)
    adopt.add_argument('--review-reference', required=True)
    adopt.add_argument('--accept-reviewed-dates', action='store_true', required=True,
                       help='Operator explicitly adopts dates; input is not automatically verified ground truth')
    analyze = sub.add_parser('analyze')
    analyze.add_argument('--archive-root', type=Path, required=True)
    analyze.add_argument('--frame-index', type=Path)
    analyze.add_argument('--date-index', type=Path, required=True)
    analyze.add_argument('--config', type=Path, required=True)
    analyze.add_argument('--results', type=Path, required=True)
    for name in ('run-id', 'project-id', 'camera-id', 'source-id', 'archive-id', 'timezone'):
        analyze.add_argument('--'+name, required=True)
    analyze.add_argument('--source-fingerprint')
    analyze.add_argument('--synthetic', action='store_true', help='Explicitly label synthetic fixture inputs only')
    analyze.add_argument('--mode', choices=['daily', 'weekly', 'all'], default='daily')
    for name in ('start', 'end', 'expected-start', 'expected-end'):
        analyze.add_argument('--'+name)
    analyze.add_argument('--minimum-support', type=int, default=2)
    diag = sub.add_parser('diagnose')
    for name in ('results', 'archive-root', 'config', 'output'):
        diag.add_argument('--'+name, type=Path, required=True)
    diag.add_argument('--run-id', required=True); diag.add_argument('--image-id', required=True)
    for command in ('manual', 'review'):
        p = sub.add_parser(command)
        p.add_argument('--results', type=Path, required=True); p.add_argument('--run-id', required=True)
        p.add_argument('--expected-revision', type=int, required=True)
        p.add_argument('--reviewer', required=True); p.add_argument('--reason', required=True)
        p.add_argument('--day')
        if command == 'manual':
            p.add_argument('--description', required=True); p.add_argument('--event-type', default='MANUAL_OBSERVATION')
            p.add_argument('--image-id', action='append', default=[])
            p.add_argument('--activity-start'); p.add_argument('--activity-end')
        else:
            p.add_argument('--action', choices=['verify', 'correct', 'reject'], required=True)
            p.add_argument('--event-id', required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'demo':
            from baufortschritt.events.demo import create_demo
            run = create_demo(args.output)
            result = dict(run_id=run['run_id'], state=run['state'], events=len(run['events']), metrics=run['metrics'])
        elif args.command == 'analyze':
            token = CancellationToken()
            previous = signal.signal(signal.SIGINT, lambda *_: token.cancel())
            try:
                run = analyze_archive(archive_root=args.archive_root, frame_index=args.frame_index, date_index=args.date_index,
                    detector=CraneDetector(load_crane_config(args.config)), store=ResultStore(args.results),
                    run_id=args.run_id, project_id=args.project_id, camera_id=args.camera_id, source_id=args.source_id,
                    archive_id=args.archive_id, timezone=args.timezone, mode=args.mode, start=args.start, end=args.end,
                    expected_start=args.expected_start, expected_end=args.expected_end, source_fingerprint=args.source_fingerprint,
                    temporal_policy=TemporalPolicy(minimum_independent_support=args.minimum_support), cancellation=token,
                    synthetic=args.synthetic)
            finally:
                signal.signal(signal.SIGINT, previous)
            result = dict(run_id=run['run_id'], state=run['state'], metrics=run['metrics'], events=len(run['events']))
        elif args.command == 'import-dates':
            result = import_dates(args.input, args.output, date_format=args.date_format, timezone=args.timezone, review_reference=args.review_reference)
        elif args.command == 'diagnose':
            result = diagnose(ResultStore(args.results), args.run_id, args.image_id, args.archive_root, load_crane_config(args.config), args.output)
        else:
            run = ResultStore(args.results).review(args.run_id, expected_revision=args.expected_revision, reviewer=args.reviewer,
                reason=args.reason, confirmed_day=args.day, action='manual' if args.command == 'manual' else args.action,
                event_id=getattr(args, 'event_id', None), event_type=getattr(args, 'event_type', 'MANUAL_OBSERVATION'),
                description=getattr(args, 'description', None), evidence_images=getattr(args, 'image_id', []),
                activity_start=getattr(args, 'activity_start', None), activity_end=getattr(args, 'activity_end', None))
            result = dict(run_id=run['run_id'], revision=run['revision'], events=len(run['events']))
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get('state', 'completed') == 'completed' else 1
    except EventError as exc:
        print(json.dumps({'error': exc.code}))
        return 2
    except (OSError, ValueError, TypeError):
        print(json.dumps({'error': 'invalid_local_operation'}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
