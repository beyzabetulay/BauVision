"""FR-EVT-009: reproducible synthetic inputs, analyzed through the real pipeline."""

from dataclasses import asdict
import csv
import json
from pathlib import Path

from baufortschritt.events.detectors.crane import CraneConfig, CraneDetector
from baufortschritt.events.models import EventError
from baufortschritt.events.pipeline import analyze_archive
from baufortschritt.events.storage import ResultStore


def synthetic_image(kind='absent', variation=0):
    import numpy as np
    # Textured neutral ground gives sufficient dynamic range; no real imagery.
    y, x = np.indices((180, 240))
    gray = (120+((x//12+y//12+variation) % 2)*60).astype(np.uint8)
    rgb = np.repeat(gray[:, :, None], 3, axis=2)
    if kind == 'present':
        rgb[22:158, 85+variation:91+variation] = (230, 15, 20)
    elif kind == 'low':
        rgb[:] = 12
    elif kind == 'red-object':
        rgb[80:90, 75:100] = (230, 15, 20)
    return rgb


def create_demo(output: Path):
    import cv2
    try:
        output.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise EventError('demo_directory_already_exists') from None
    archive = output/'archive'
    (archive/'images').mkdir(parents=True)
    images = [('absent', 0), ('low', 0), ('present', 0), ('present', 0), ('present', 1), ('low', 0), ('present', 2)]
    frame_rows = []
    date_rows = []
    days = ['2030-01-01', '2030-01-02', '2030-01-04', '2030-01-04', '2030-01-05', '2030-01-06', '2030-01-07']
    for ordinal, ((kind, variation), day) in enumerate(zip(images, days), 1):
        name = f'images/frame_{ordinal:08d}.png'
        rgb = synthetic_image(kind, variation)
        ok, encoded = cv2.imencode('.png', cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        if not ok:
            raise EventError('synthetic_encoding_failed')
        (archive/name).write_bytes(encoded.tobytes())
        frame_rows.append([str(ordinal), name, ordinal*10, 1, 25, str(ordinal*10/25), 240, 180])
        date_rows.append([name, day, '14' if ordinal in (3, 4) else '',
            '2030-01-04T14:33:21+01:00' if ordinal in (3, 4) else '', 'synthetic-review',
            f'capture-{3 if ordinal == 4 else ordinal}', 'true' if ordinal == 1 else '', ordinal])
    for path, headings, rows in [
        (archive/'frame_index.csv', ['frame_id', 'filename', 'pts', 'time_base_num', 'time_base_den', 'pts_seconds', 'width', 'height'], frame_rows),
        (output/'reviewed-dates.csv', ['image_ref', 'date', 'hour', 'exact_timestamp', 'review_reference', 'capture_group', 'visibility_reviewed', 'source_order'], date_rows),
    ]:
        with path.open('x', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream); writer.writerow(headings); writer.writerows(rows)
    cfg = CraneConfig()
    with (output/'detector.toml').open('x') as stream:
        for key, value in asdict(cfg).items():
            stream.write(f'{key} = {json.dumps(value)}\n')
    (output/'operator.local.toml').write_text('''schema_version = 1
acknowledge_local_private_data = true
synthetic = true
results_root = "results"

[[archives]]
archive_id = "synthetic-archive"
source_id = "synthetic-source"
project_id = "synthetic-project-a"
camera_id = "synthetic-camera-a-1"
timezone = "Europe/Berlin"
root = "archive"
''')
    return analyze_archive(archive_root=archive, frame_index=archive/'frame_index.csv', date_index=output/'reviewed-dates.csv',
        detector=CraneDetector(cfg), store=ResultStore(output/'results'), run_id='synthetic-demo',
        project_id='synthetic-project-a', camera_id='synthetic-camera-a-1', source_id='synthetic-source',
        archive_id='synthetic-archive', timezone='Europe/Berlin', synthetic=True, mode='all')
