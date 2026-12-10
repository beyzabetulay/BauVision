"""NFR-DEP-001: local container bootstrap, using the existing synthetic pipeline."""

import json
import os
from pathlib import Path

from backend.app.config import ApplicationSettings, load_operator_config
from baufortschritt.events.models import EventError
from baufortschritt.events.storage import ResultStore


def prepare_demo(output: Path) -> Path:
    """Initialize once; incomplete/corrupt state fails without replacing user work."""
    from baufortschritt.events.demo import create_demo

    if not output.exists():
        create_demo(output)
    config_path = output / 'operator.local.toml'
    config = load_operator_config(config_path)
    if not config.synthetic or config.results_root != (output / 'results').resolve():
        raise EventError('invalid_persisted_demo')
    run = ResultStore(config.results_root).load('synthetic-demo')
    if not run['synthetic'] or run['state'] != 'completed':
        raise EventError('invalid_persisted_demo')
    return config_path


def settings_for_container() -> ApplicationSettings:
    mode = os.environ.get('BAUFORTSCHRITT_CONTAINER_MODE', 'demo')
    if mode == 'demo':
        if os.environ.get('BAUFORTSCHRITT_LOCAL_CONFIG'):
            raise ValueError('Demo mode must not consume operator configuration')
        state = Path(os.environ.get('BAUFORTSCHRITT_STATE_ROOT', '/var/lib/baufortschritt'))
        os.environ['BAUFORTSCHRITT_LOCAL_CONFIG'] = str(prepare_demo(state / 'demo'))
    elif mode == 'operator':
        if not os.environ.get('BAUFORTSCHRITT_LOCAL_CONFIG'):
            raise ValueError('Operator mode requires explicit configuration')
    else:
        raise ValueError('Unsupported container mode')
    return ApplicationSettings.from_environment()


def main() -> int:
    try:
        settings = settings_for_container()
        # Import after bootstrap; main.py's module app reads the same validated config.
        from backend.app.main import create_app
        import uvicorn

        application = create_app(settings)
    except (EventError, OSError, ValueError):
        print(json.dumps({'error': 'container_initialization_failed',
                          'action': 'inspect_local_state_without_overwriting_results'}), flush=True)
        return 2
    uvicorn.run(application, host='0.0.0.0', port=8000, proxy_headers=False,
                workers=1, access_log=False, timeout_graceful_shutdown=20)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
