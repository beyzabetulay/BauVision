# Synthetic fixtures only

The foundation uses `configs/profiles/synthetic-camera.toml` as its shared synthetic
fixture and creates malformed variants under `.pytest_tmp/`. There are no real
images, videos, schedules, IFC files, OCR outputs or pilot labels here.

Future fixtures must be generated from synthetic inputs. Prefer small text
generators over committed binary media. Describe construction and expected
outcomes; never copy company media into tests or bypass ignore rules casually.
