# Local Docker Compose operation

This runs the existing application on one approved local computer. It does not
provide authenticated network deployment. No company input is needed for the demo.
Docker Engine and Compose are prerequisites; no host Python/Node, CUDA or GPU is
required. Public image/PyPI/npm/Debian acquisition is a separately approved build
step. Runtime processing is local with no external service or model download.

## Synthetic quick start

From the repository root:

```fish
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=50
```

Open `http://127.0.0.1:5173`. Select Beispielprojekt A / Beispielkamera 1 and open
Bautagebuch, select the crane event and its evidence. Terminplan shows its daily
uncertainty interval, or a milestone after explicit manual verification. The existing
German/English/Turkish resources and Light/Dark/System preferences are unchanged.
Optional hours remain evidence details; date-only observations never gain midnight.

`backend.container` calls the existing `create_demo` pipeline only when the demo
directory does not exist. The named `baufortschritt_application-state` volume contains
the seven synthetic images, operational date mapping, results, feature cache and
append-only reviews. Existing state is validated and reused, never silently rebuilt.
Incomplete initialization/corrupt snapshots fail startup and require inspection.

```fish
docker compose restart
docker compose down
docker compose up -d
```

Restart and ordinary `down` preserve the volume. Do not use `down --volumes`, volume
pruning or delete result/review files to fix a startup error. Before deliberate
state migration/removal, stop services and make a company-approved local backup;
backup/restore policy and power-loss durability are not certified by this feature.
Review files, detector parameters and image hashes must remain together.

## Services and boundaries

| Service | Runtime | Host access | Storage |
| --- | --- | --- | --- |
| backend | Python 3.12, installed engine, FastAPI/Uvicorn, FFmpeg/ffprobe, Tesseract English | No published host port; internal Compose network only | Named state volume or explicit result bind |
| frontend | Compiled React/TypeScript assets served by non-root Nginx | Only `127.0.0.1:5173` | Read-only image and temporary files |

Nginx proxies same-origin `/api` requests, strips forwarded-address headers and
resolves the backend through Docker DNS. Uvicorn never infers client identities
from proxy headers. Only `BAUFORTSCHRITT_TRUSTED_PROXY_IP` allows the one configured
internal proxy, with the original Host/Origin/cross-site/write-header guards intact.
The backend has no connection to the frontend's additional bridge network. That
bridge enables host port publication and is not an outbound firewall. No external
runtime endpoints, CDN assets or telemetry exporters are configured.

Both services run non-root with read-only roots, tmpfs, no added capabilities,
`no-new-privileges`, bounded CPU/memory/PIDs and rotating Docker logs. Backend
readiness precedes frontend startup; frontend health checks include the API proxy.
These are operational controls, not authentication, certified hostile-file isolation,
general OCR accuracy or company production-readiness approval. Application
`BAUFORTSCHRITT_ENV` deliberately remains `development`; `production` is rejected.

## Explicit existing-archive operation — Fedora/Fish

Perform this independently with company authorization. Development agents never
inspect these inputs. Stop the demo before changing the service configuration:

```fish
docker compose down
read -l -P 'Authorized existing archive directory: ' archive_root
read -l -P 'Dedicated local operator configuration directory: ' operator_root
read -l -P 'Separate writable results directory: ' results_root
mkdir -p "$operator_root" "$results_root"
set -gx BAUFORTSCHRITT_ARCHIVE_ROOT (realpath -- "$archive_root")
set -gx BAUFORTSCHRITT_OPERATOR_ROOT (realpath -- "$operator_root")
set -gx BAUFORTSCHRITT_RESULTS_ROOT (realpath -- "$results_root")
set -gx BAUFORTSCHRITT_LOCAL_UID (id -u)
set -gx BAUFORTSCHRITT_LOCAL_GID (id -g)
cp -n compose.operator.example.yaml compose.operator.local.yaml
cp -n configs/events/synthetic-container-operator.toml "$operator_root/operator.local.toml"
cp -n configs/events/synthetic-crane.toml "$operator_root/crane.local.toml"
micro "$operator_root/operator.local.toml" "$operator_root/crane.local.toml"
```

Use a regular unprivileged operator account. The UID/GID override gives that user
write access to their own result directory without a privileged/root initializer.
Do not overwrite existing configuration files: use new directories for initial setup.
Keep operator configuration outside both build contexts where practical. The tracked
example is synthetic: for actual private operation deliberately set `synthetic=false`,
choose your project/camera/source/archive identifiers and IANA timezone, and retain
`acknowledge_local_private_data=true`. Container paths are:

```toml
results_root = "/results"
# Within the configured [[archives]] entry:
root = "/inputs/archive"
```

Use the actual camera's reviewed ROI/HSV/visibility parameters in `crane.local.toml`.
The archive may contain `images/` and `frame_index.csv`; it is mounted **read-only**,
including any videos under that root. No re-extraction is required. If a separate
video file is needed, add only that specific file as another read-only bind with
`create_host_path: false`; never mount a home directory or Docker socket.

Prepare reviewed **operational** dates in `$operator_root/reviewed-dates.csv`, following
the [construction guide](construction-events.md). Minimal columns are
`image_ref,date,review_reference`; optional hour/exact timestamp/capture group/source
order/visibility retain their meanings. Evaluation labels are not automatic runtime
verification. Unknown dates remain explicit; do not derive them from PTS or FPS.

Validate the override and analyze a small existing subset using a fresh run ID:

```fish
micro "$operator_root/reviewed-dates.csv"
docker compose -f compose.yaml -f compose.operator.local.yaml config --quiet
read -l -P 'New run ID: ' run_id
read -l -P 'Project ID from operator configuration: ' project_id
read -l -P 'Camera ID from operator configuration: ' camera_id
read -l -P 'Source ID from operator configuration: ' source_id
read -l -P 'Archive ID from operator configuration: ' archive_id
read -l -P 'Camera IANA timezone: ' camera_zone
docker compose -f compose.yaml -f compose.operator.local.yaml run --rm --no-deps backend \
  python -m baufortschritt.events.cli analyze \
  --archive-root /inputs/archive --frame-index /inputs/archive/frame_index.csv \
  --date-index /operator/reviewed-dates.csv --config /operator/crane.local.toml \
  --results /results --run-id "$run_id" --project-id "$project_id" --camera-id "$camera_id" \
  --source-id "$source_id" --archive-id "$archive_id" --timezone "$camera_zone" --mode daily
docker compose -f compose.yaml -f compose.operator.local.yaml up --build -d
docker compose -f compose.yaml -f compose.operator.local.yaml ps
```

For an independently dated subset without a frame index, omit `--frame-index`.
Use `--start YYYY-MM-DD --end YYYY-MM-DD` for targeted refinement and a fresh run ID.
The CLI uses the same persistent feature cache in `/results`; it does not change
archive masters. Omit `--synthetic` for real inputs; add it only for synthetic fixtures.
Operator configuration/result scope and IDs must match. Open the same application URL,
select the configured scope and generated run, inspect evidence, and explicitly record
manual observations or reviews in Bautagebuch. The existing CLI `manual`, `review`
and `diagnose` commands are also available through `docker compose ... run`; diagnostics
must target a new path under writable `/results`, never `/inputs/archive`.

Use the same two `-f` options for subsequent `restart`, `logs` and `down`. Private
configuration, results, labels and diagnostics stay local and out of Git/images.
The demo named volume remains separate and can be reused by returning to plain
`docker compose up -d` after stopping the operator stack. Bind mounts are never
created automatically when a source path is missing.

## Troubleshooting and updates

- **Socket permission denied:** obtain company-approved Docker daemon/rootless
  access. Do not chmod the socket, mount it into containers or run privileged mode.
- **Port occupied:** stop the other local service deliberately or stop the development
  Vite server. This deployment intentionally uses only `127.0.0.1:5173`.
- **Subnet overlap:** select another unused RFC1918 `/29` and its `.3` proxy address
  together, then recreate only this stack. Example Fish exports:
  `set -gx BAUFORTSCHRITT_DOCKER_SUBNET 10.203.158.0/29` and
  `set -gx BAUFORTSCHRITT_DOCKER_PROXY_IP 10.203.158.3`.
- **Unhealthy API/403:** inspect `docker compose logs --tail=50`, configuration,
  configured proxy address, scope and mounted paths. Do not disable the local guard
  or add forwarded-header trust to bypass an error. Readiness is distinct from analysis accuracy.
- **Write denied:** verify the operator UID/GID and dedicated result-directory ownership.
  On SELinux-enforcing Fedora, DAC permissions alone may be insufficient. Ask the
  company host administrator for appropriate labels on dedicated input/config/result
  paths; a deliberate `bind.selinux: Z` override relabels a path and must not be used
  on broad/shared/system directories. Do not disable SELinux or alter original-media
  labels without approval. SELinux host validation remains a separate operator check.
- **Incomplete/corrupt state:** preserve it and the reviews; inspect local backups
  and restore a verified consistent copy. Startup will not overwrite it automatically.
- **Build downloads unavailable:** first builds require the approved public images,
  wheels/npm closure and Debian packages. Build failures are not bypassed with
  placeholder images. After a successful build, restart needs no package download.

Update source and rebuild with `docker compose up --build -d`. Base image digests,
Python runtime pins and npm lock are explicit; review and update them deliberately.
`requirements-runtime.lock` is the runtime subset of `requirements-dev.lock`, not
the original research `requirements.txt`. Debian packages receive repository security
updates during a fresh build, so this is not a byte-reproducible snapshot mirror.
Record `docker compose exec backend ffmpeg -version`, `tesseract --version` and
`python -m pip freeze` locally when comparing environments. No images are published.

## Verification

With the default synthetic stack running and existing `.venv` available:

```fish
docker compose config --quiet
.venv/bin/python backend/tests/audit_docker_contexts.py
.venv/bin/python backend/tests/smoke_docker.py
```

The first Python script exports actual Docker-filtered contexts with a no-network
`FROM scratch` build and checks only reviewed source files are present. New source
files require explicit `.dockerignore` allowlist updates. It writes ignored local
scratch, never generated tracked outputs. Build provenance attestations are disabled
to avoid embedding automatic Git-source metadata in application images.

The smoke requires the default synthetic stack, checks health/static assets, scoped
catalog/events/daily data/evidence, rejected unsafe requests and actual host bindings,
records an explicitly synthetic review, then restarts both services and verifies
unchanged persistent file hashes/mtime and review revision. It leaves the services
running and never prunes volumes. It refuses operator bind mounts/non-synthetic data.
It is real Docker/HTTP execution, not browser execution or detector accuracy.
Run the normal pytest/frontend regression commands separately as documented in README.
