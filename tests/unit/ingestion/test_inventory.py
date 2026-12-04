"""FR-INV-001: source identity, scoped duplicates, profiles and atomic registration."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from decimal import Decimal
from fractions import Fraction

import pytest

from baufortschritt.core.identifiers import CameraId, ProjectId, SourceId
from baufortschritt.ingestion import (
    AuthorizedLocalSource, CameraProfileReference, ContentFingerprint, ErrorCode,
    InventoryError, RegistrationResult, RegistrationStatus, SourceInventory, SourceType, VideoMetadata,
)


def test_registration_and_idempotent_reuse(local_source, camera_profile, inspector):
    inventory = SourceInventory(inspector)
    first = inventory.register(local_source, project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile, source_id='source-one')
    assert first.status == RegistrationStatus.REGISTERED
    assert isinstance(first.registration.source_id, SourceId)
    assert isinstance(first.registration.project_id, ProjectId)
    assert first.registration.provenance.registered_at_utc.utcoffset().total_seconds() == 0
    assert first.registration.profile == CameraProfileReference.from_profile(camera_profile)
    assert str(local_source.path) not in repr(first.registration)
    assert local_source.path.name not in repr(asdict(first.registration))
    again = inventory.register(local_source, project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    assert again.status == RegistrationStatus.REUSED
    assert again.registration is first.registration
    assert len(inventory.registrations) == 1
    with pytest.raises(ValueError):
        RegistrationResult(first.registration, RegistrationStatus.DUPLICATE_CONTENT)
    with pytest.raises(ValueError):
        RegistrationResult(first.registration, RegistrationStatus.REGISTERED, (SourceId('another'),))


@pytest.mark.parametrize('bad', ['', '../escape', '/absolute', 'con', 'com1', 'Upper Case', 'x' * 65, None])
def test_invalid_identifiers(bad):
    for kind in (ProjectId, CameraId, SourceId):
        with pytest.raises(ValueError):
            kind(bad)


@pytest.mark.parametrize('overrides', [
    {'project_id': 'other-project'}, {'camera_id': 'other-camera'},
    {'project_id': '../escape'}, {'source_id': ''}, {'profile': None},
])
def test_association_fails_before_source_io(local_source, camera_profile, inspector, overrides):
    inventory = SourceInventory(inspector)
    options = dict(project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    options.update(overrides)
    missing = AuthorizedLocalSource(local_source.root, local_source.root / 'not-present.mp4')
    with pytest.raises(InventoryError) as error:
        inventory.register(missing, **options)
    assert error.value.code == ErrorCode.INVALID_ASSOCIATION
    assert inspector.calls == 0 and not inventory.registrations


def test_duplicate_content_separate_locations_and_cameras(local_source, camera_profile, inspector):
    inventory = SourceInventory(inspector)
    options = dict(project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    first = inventory.register(local_source, **options)
    copy = local_source.root / 'second.mp4'
    copy.write_bytes(local_source.path.read_bytes())
    second = inventory.register(AuthorizedLocalSource(local_source.root, copy), **options)
    assert second.status == RegistrationStatus.DUPLICATE_CONTENT
    assert second.duplicate_source_ids == (first.registration.source_id,)
    assert second.registration.source_id != first.registration.source_id
    assert second.registration.file.content == first.registration.file.content
    changed_camera = replace(camera_profile, camera_id='second-camera')
    third = inventory.register(local_source, project_id=camera_profile.project_id, camera_id='second-camera', profile=changed_camera)
    assert third.status == RegistrationStatus.DUPLICATE_CONTENT
    assert len(inventory.registrations) == 3


def test_identical_cross_project_content_does_not_leak_registration_ids(local_source, camera_profile, inspector):
    inventory = SourceInventory(inspector)
    first = inventory.register(local_source, project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    other_profile = replace(camera_profile, project_id='other-project')
    second = inventory.register(local_source, project_id='other-project', camera_id=camera_profile.camera_id, profile=other_profile)
    assert second.status == RegistrationStatus.REGISTERED
    assert second.duplicate_source_ids == ()
    assert second.registration.source_id != first.registration.source_id
    assert second.registration.file.content == first.registration.file.content


def test_explicit_identity_conflicts_and_profile_changes(local_source, camera_profile, inspector):
    inventory = SourceInventory(inspector)
    options = dict(project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    first = inventory.register(local_source, **options, source_id='chosen-source')
    assert inventory.register(local_source, **options, source_id='chosen-source').status == RegistrationStatus.REUSED
    changed_profile = replace(camera_profile, capture_interval_minutes=30)
    with pytest.raises(InventoryError) as error:
        inventory.register(local_source, **{**options, 'profile': changed_profile}, source_id='chosen-source')
    assert error.value.code == ErrorCode.REGISTRATION_CONFLICT
    changed = inventory.register(local_source, **{**options, 'profile': changed_profile})
    assert changed.registration.profile.sha256 != first.registration.profile.sha256
    assert changed.registration.source_id != first.registration.source_id
    local_source.path.write_bytes(b'changed content')
    with pytest.raises(InventoryError) as error:
        inventory.register(local_source, **options, source_id='chosen-source')
    assert error.value.code == ErrorCode.REGISTRATION_CONFLICT
    assert len(inventory.registrations) == 2


def test_archives_are_hash_only_and_unknown_types_require_explicit_intent(local_source, camera_profile, inspector):
    inventory = SourceInventory(inspector)
    options = dict(project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    archive = local_source.root / 'synthetic.ZIP'
    archive.write_bytes(b'synthetic archive placeholder, not a parsed archive')
    result = inventory.register(AuthorizedLocalSource(local_source.root, archive), **options)
    assert result.registration.source_type == SourceType.IMAGE_ARCHIVE
    assert result.registration.metadata is None and inspector.calls == 0
    unknown = local_source.root / 'synthetic.bin'
    unknown.write_bytes(b'synthetic')
    reference = AuthorizedLocalSource(local_source.root, unknown)
    with pytest.raises(InventoryError) as error:
        inventory.register(reference, **options)
    assert error.value.code == ErrorCode.UNSUPPORTED_TYPE
    assert inventory.register(reference, **options, source_type=SourceType.VIDEO).registration.metadata is not None
    with pytest.raises(InventoryError):
        inventory.register(reference, **options, source_type='video')


@pytest.mark.parametrize('failure', ['mutate', 'timeout', 'size', 'wrong-result'])
def test_failed_inspection_never_publishes_registration(local_source, camera_profile, failure):
    class Inspector:
        def inspect(self, source):
            if failure == 'mutate':
                original = source.path.read_bytes()
                source.path.write_bytes(b'X' * len(original))
            if failure == 'timeout':
                raise InventoryError(ErrorCode.PROBE_TIMEOUT)
            if failure == 'wrong-result':
                return None
            return VideoMetadata(stream_index=0, file_size_bytes=99999 if failure == 'size' else None)
    inventory = SourceInventory(Inspector())
    with pytest.raises(InventoryError):
        inventory.register(local_source, project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    assert inventory.registrations == ()


def test_concurrent_retries_reuse_one_registration(local_source, camera_profile, inspector):
    inventory = SourceInventory(inspector)
    def register(_):
        return inventory.register(local_source, project_id=camera_profile.project_id, camera_id=camera_profile.camera_id, profile=camera_profile)
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(register, range(8)))
    assert len({result.registration.source_id for result in results}) == 1
    assert sum(result.status == RegistrationStatus.REGISTERED for result in results) == 1
    assert len(inventory.registrations) == 1


def test_direct_value_invariants():
    from pathlib import Path
    with pytest.raises(ValueError):
        AuthorizedLocalSource(Path('.'), Path('invalid\0name'))
    with pytest.raises(ValueError):
        ContentFingerprint('invalid', 1)
    with pytest.raises(ValueError):
        ContentFingerprint('a' * 64, True)
    for values in [{'width': 0}, {'nominal_frame_rate': 30}, {'average_frame_rate': Fraction(-1)}, {'stream_duration_seconds': Decimal('NaN')}]:
        with pytest.raises(ValueError):
            VideoMetadata(stream_index=0, **values)
