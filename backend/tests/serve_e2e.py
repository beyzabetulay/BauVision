"""Synthetic-only Playwright server; separate from pytest discovery and local data."""

import argparse
from pathlib import Path

import uvicorn

from backend.app.config import ApplicationSettings
from backend.app.main import create_app
from baufortschritt.events.demo import create_demo


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    create_demo(args.output)
    app = create_app(ApplicationSettings('test', args.output/'operator.local.toml'))
    uvicorn.run(app, host='127.0.0.1', port=args.port)


if __name__ == '__main__':
    main()
