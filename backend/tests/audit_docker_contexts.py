"""NFR-SEC-001: inspect actual BuildKit-filtered contexts, without image downloads.

Exports only the files admitted by each .dockerignore through a scratch build.
Only reviewed tracked paths are read after validating the exported file inventory.
Outputs stay in ignored workspace scratch; this is not a universal secret scanner.
"""

from pathlib import Path
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    scratch = ROOT / '.build-tmp'
    scratch.mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix='docker-context-audit-', dir=scratch))
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    backend_allowed = {name for name in tracked if (
        name.startswith('src/baufortschritt/') and name.endswith('.py')
        or name.startswith('backend/app/') and name.endswith('.py')
        or name in {'backend/__init__.py', 'backend/container.py', 'pyproject.toml',
                    'README.md', 'requirements-runtime.lock'})}
    frontend_allowed = {name.removeprefix('frontend/') for name in tracked if name.startswith('frontend/')}
    counts = {}
    for label, context, allowed, required in [
        ('backend', ROOT, backend_allowed, {'backend/app/main.py', 'backend/container.py', 'src/baufortschritt/__init__.py'}),
        ('frontend', ROOT/'frontend', frontend_allowed, {'src/main.tsx', 'index.html', 'package-lock.json', 'nginx.conf'}),
    ]:
        destination = output / label
        result = subprocess.run(['docker', 'build', '--network=none', '--file', '-', '--output',
                                 'type=local,dest='+str(destination), str(context)],
                                input=b'FROM scratch\nCOPY . /\n', cwd=ROOT,
                                capture_output=True, timeout=90)
        (output/(label+'.log')).write_bytes(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError('BuildKit context export failed; inspect ignored audit logs')
        paths = {path.relative_to(destination).as_posix() for path in destination.rglob('*')
                 if path.is_file() or path.is_symlink()}
        if not paths <= allowed or not required <= paths:
            raise RuntimeError('Build context includes unreviewed paths or lacks application sources')
        expected_sources = {name for name in allowed if name.endswith(('.py', '.ts', '.tsx', '.css'))}
        if not expected_sources <= paths:
            raise RuntimeError('Update the explicit Docker allowlist for new reviewed application sources')
        for name in paths:
            path = destination/name
            if path.is_symlink() or any(part in {'.git', 'node_modules', '.venv', '__pycache__', 'experiments',
                                                'results', 'configs', '.build-tmp'} for part in Path(name).parts):
                raise RuntimeError('Forbidden artifact in Docker build context')
            if '.local.' in name or path.name.startswith('.env') or path.read_bytes() != (context/name).read_bytes():
                raise RuntimeError('Unexpected Docker context contents')
        counts[label] = dict(files=len(paths), bytes=sum((destination/name).stat().st_size for name in paths))
    print(json.dumps(dict(result='PASS', contexts=counts, source='actual BuildKit COPY export',
                          private_data_read=False), sort_keys=True))


if __name__ == '__main__':
    main()
