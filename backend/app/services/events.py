"""Local result adapter: no detection in request handlers and no archive discovery."""

from threading import RLock

from baufortschritt.events.archive import image_bytes
from baufortschritt.events.models import EventError
from baufortschritt.events.storage import ResultStore, child


class EventService:
    def __init__(self, config):
        self.config = config
        self.store = ResultStore(config.results_root)
        self._cache = {}
        self._lock = RLock()

    def binding(self, run):
        for item in self.config.archives:
            if (item.project_id, item.camera_id, item.archive_id, item.source_id, item.timezone) == (
                run['project_id'], run['camera_id'], run['archive_id'], run['source_id'], run['timezone']):
                if self.config.synthetic and not run['synthetic']:
                    break
                return item
        raise EventError('scope_not_authorized')

    def runs(self, project_id, camera_id):
        result = []
        for run in self.store.list_runs():
            if (run['project_id'], run['camera_id']) != (project_id, camera_id):
                continue
            self.binding(run)
            result.append(run)
        return result

    def load(self, project_id, camera_id, run_id):
        with self._lock:
            directory = child(self.store.root, 'runs', run_id)
            try:
                info = child(directory, 'run.json').stat()
                signature = (info.st_mtime_ns, info.st_size, directory.stat().st_mtime_ns)
            except OSError:
                raise EventError('analysis_unavailable') from None
            cached = self._cache.get(run_id)
            if cached is None or cached[0] != signature:
                run = self.store.load(run_id)
                # Bound application metadata cache; no image arrays are retained.
                if len(self._cache) >= 8:
                    self._cache.pop(next(iter(self._cache)))
                self._cache[run_id] = signature, run
            run = self._cache[run_id][1]
            if (run['project_id'], run['camera_id']) != (project_id, camera_id):
                raise EventError('scope_not_authorized')
            self.binding(run)
            return run

    def evidence(self, run, image_id):
        binding = self.binding(run)
        reference = self.store.evidence(run, image_id)
        raw, sha = image_bytes(binding.root, reference['relative_file'])
        if sha != reference['sha256']:
            raise EventError('evidence_integrity_failed')
        return raw

    def review(self, project_id, camera_id, run_id, **kwargs):
        self.load(project_id, camera_id, run_id)
        result = self.store.review(run_id, **kwargs)
        with self._lock:
            self._cache.pop(run_id, None)
        return result
