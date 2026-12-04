"""FR-INV-003: precise header metadata and native failures; no frame decoding."""

from decimal import Decimal
from fractions import Fraction
import json
import subprocess

import pytest

from baufortschritt.ingestion import ErrorCode, FfprobeConfig, FfprobeInspector, InventoryError, parse_video_metadata


def test_rational_rates_and_vfr_metadata_remain_distinct(metadata_document):
    metadata = parse_video_metadata(json.dumps(metadata_document))
    assert metadata.nominal_frame_rate == Fraction(30000, 1001)
    assert metadata.average_frame_rate == Fraction(24000, 1001)
    assert metadata.duration_seconds == Decimal("1.234567890123456789")
    assert metadata.declared_frame_count is None
    assert metadata.file_size_bytes == 20


def test_unknown_values_are_not_zero_or_estimated():
    metadata = parse_video_metadata('{"streams":[{"index":0,"codec_type":"video","r_frame_rate":"0/0","avg_frame_rate":"N/A"}]}')
    assert metadata.width is None and metadata.height is None
    assert metadata.duration_seconds is None and metadata.file_size_bytes is None
    assert metadata.declared_frame_count is None and metadata.nominal_frame_rate is None
    metadata = parse_video_metadata('{"format":{"duration":"1000","size":"0"},"streams":[{"index":0,"codec_type":"video","duration":"0","nb_frames":"0","r_frame_rate":"60/1"}]}')
    assert metadata.duration_seconds == Decimal(0)
    assert metadata.container_duration_seconds == Decimal(1000)
    assert metadata.declared_frame_count == 0 and metadata.file_size_bytes == 0


def test_zero_header_dimensions_mean_unknown_and_optional_labels_can_be_absent():
    metadata = parse_video_metadata('{"streams":[{"index":0,"codec_type":"video","width":0,"height":0,"codec_name":"N/A"}],"format":{"format_name":"N/A"}}')
    assert metadata.width is None and metadata.height is None
    assert metadata.codec is None and metadata.container_format is None


def test_large_json_exponents_do_not_expand_into_unbounded_rationals():
    for exponent in (1000000000, -1000000000):
        payload = '{"streams":[{"index":0,"codec_type":"video","avg_frame_rate":1e' + str(exponent) + '}]}'
        with pytest.raises(InventoryError) as error:
            parse_video_metadata(payload)
        assert error.value.code == ErrorCode.INVALID_METADATA


def test_multiple_stream_policy_and_cover_art(metadata_document):
    base = metadata_document['streams'][0]
    metadata_document['streams'] = [
        {**base, 'index': 0, 'disposition': {'default': 1, 'attached_pic': 1}},
        {**base, 'index': 7, 'disposition': {'default': 1}},
        {**base, 'index': 2, 'disposition': {'default': 1}},
        {**base, 'index': 1, 'disposition': {'default': 0}},
    ]
    assert parse_video_metadata(json.dumps(metadata_document)).stream_index == 2
    metadata_document['streams'].reverse()
    assert parse_video_metadata(json.dumps(metadata_document)).stream_index == 2
    for stream in metadata_document['streams']:
        stream['disposition']['default'] = 0
    assert parse_video_metadata(json.dumps(metadata_document)).stream_index == 1


def test_normalized_string_stream_index_uses_shared_selection_policy(metadata_document):
    metadata_document['streams'][0]['index'] = '0002'
    assert parse_video_metadata(json.dumps(metadata_document)).stream_index == 2


@pytest.mark.parametrize(('field', 'value'), [
    ('width', -1), ('height', -1), ('width', True), ('nb_frames', '-1'),
    ('nb_frames', '1.5'), ('nb_frames', 2.0), ('nb_frames', False),
    ('r_frame_rate', '1/0'), ('r_frame_rate', '0/1'), ('r_frame_rate', '-2/1'),
    ('avg_frame_rate', True), ('duration', 'NaN'), ('duration', 'Infinity'),
    ('duration', '-1'), ('index', -1), ('index', None), ('codec_name', '/private/name'),
    ('disposition', {'default': 2}),
])
def test_invalid_metadata_fields(metadata_document, field, value):
    metadata_document['streams'][0][field] = value
    with pytest.raises(InventoryError) as error:
        parse_video_metadata(json.dumps(metadata_document))
    assert error.value.code == ErrorCode.INVALID_METADATA


@pytest.mark.parametrize('payload', ['invalid', '[]', '{}', '{"streams":{}}', '{"streams":[null]}', '{"streams":[],"streams":[]}', '{"streams":[],"value":NaN}'])
def test_malformed_json_and_structures(payload):
    with pytest.raises(InventoryError) as error:
        parse_video_metadata(payload)
    assert error.value.code == ErrorCode.INVALID_METADATA


@pytest.mark.parametrize('streams', [[], [{'index': 0, 'codec_type': 'audio'}], [{'index': 0, 'codec_type': 'video', 'disposition': {'attached_pic': 1}}]])
def test_missing_video_streams(streams):
    with pytest.raises(InventoryError) as error:
        parse_video_metadata(json.dumps({'streams': streams}))
    assert error.value.code == ErrorCode.NO_VIDEO


def test_count_contradiction_duplicate_indices_and_private_fields(metadata_document):
    stream = metadata_document['streams'][0]
    stream.update(nb_frames='0', duration='1')
    with pytest.raises(InventoryError):
        parse_video_metadata(json.dumps(metadata_document))
    stream['nb_frames'] = '40'
    metadata_document['streams'].append(dict(stream))
    with pytest.raises(InventoryError):
        parse_video_metadata(json.dumps(metadata_document))
    metadata_document['streams'].pop()
    metadata_document['format']['filename'] = '/synthetic-private/secret-name.mp4'
    metadata = parse_video_metadata(json.dumps(metadata_document))
    assert metadata.declared_frame_count == 40
    assert 'secret-name' not in repr(metadata)


def test_local_argument_array_no_decode_and_configured_executable(local_source, metadata_document, monkeypatch):
    monkeypatch.setenv('FFREPORT', 'file=synthetic-private-report.log')
    metadata_document['format']['size'] = str(local_source.path.stat().st_size)
    seen = []
    def runner(arguments, **kwargs):
        seen.append((arguments, kwargs))
        return subprocess.CompletedProcess(arguments, 0, json.dumps(metadata_document), '')
    metadata = FfprobeInspector(FfprobeConfig(executable='approved ffprobe', timeout_seconds=2.5), runner=runner).inspect(local_source)
    arguments, options = seen[0]
    assert arguments[0] == 'approved ffprobe'
    assert arguments[-2:] == ['-i', str(local_source.path.resolve())]
    assert arguments[arguments.index('-protocol_whitelist') + 1] == 'file'
    assert '-nofind_stream_info' in arguments
    assert not {'-count_frames', '-show_frames', '-show_packets'}.intersection(arguments)
    assert not {'concat', 'hls', 'image2'}.intersection(arguments[arguments.index('-format_whitelist') + 1].split(','))
    assert options['shell'] is False and options['timeout'] == 2.5
    assert options['stdin'] == subprocess.DEVNULL
    assert 'FFREPORT' not in options['env']
    assert 'approved ffprobe' not in repr(FfprobeConfig(executable='approved ffprobe'))
    assert metadata.width == 640


@pytest.mark.parametrize(('failure', 'code'), [
    (FileNotFoundError('private path'), ErrorCode.PROBE_MISSING),
    (subprocess.TimeoutExpired('private command', 1), ErrorCode.PROBE_TIMEOUT),
    (PermissionError('private executable'), ErrorCode.PROBE_FAILED),
])
def test_subprocess_failures_are_classified(local_source, failure, code):
    def runner(*args, **kwargs): raise failure
    with pytest.raises(InventoryError) as error:
        FfprobeInspector(runner=runner).inspect(local_source)
    assert error.value.code == code
    assert 'private' not in str(error.value)
    assert error.value.__suppress_context__


@pytest.mark.parametrize(('status', 'stdout', 'limit', 'code'), [
    (1, '', 1000, ErrorCode.PROBE_FAILED), (0, 'invalid', 1000, ErrorCode.INVALID_METADATA),
    (0, '{}', 1, ErrorCode.INVALID_METADATA), (0, b'bytes', 1000, ErrorCode.INVALID_METADATA),
    (0, '\ud800', 1000, ErrorCode.INVALID_METADATA),
])
def test_malformed_or_failed_subprocess_results(local_source, status, stdout, limit, code):
    def runner(arguments, **kwargs): return subprocess.CompletedProcess(arguments, status, stdout, 'private stderr')
    with pytest.raises(InventoryError) as error:
        FfprobeInspector(FfprobeConfig(max_response_bytes=limit), runner=runner).inspect(local_source)
    assert error.value.code == code
    assert 'private' not in str(error.value)


def test_reported_size_mismatch_and_mutation(local_source, metadata_document):
    def runner(arguments, **kwargs): return subprocess.CompletedProcess(arguments, 0, json.dumps(metadata_document), '')
    with pytest.raises(InventoryError) as error:
        FfprobeInspector(runner=runner).inspect(local_source)
    assert error.value.code == ErrorCode.INVALID_METADATA
    def mutating_runner(arguments, **kwargs):
        local_source.path.write_bytes(b'changed source')
        return runner(arguments, **kwargs)
    with pytest.raises(InventoryError) as error:
        FfprobeInspector(runner=mutating_runner).inspect(local_source)
    assert error.value.code == ErrorCode.SOURCE_CHANGED


@pytest.mark.parametrize('options', [{'timeout_seconds': 0}, {'timeout_seconds': True}, {'timeout_seconds': float('nan')}, {'executable': ''}, {'max_response_bytes': 0}])
def test_invalid_adapter_configuration(options):
    with pytest.raises(ValueError):
        FfprobeConfig(**options)
