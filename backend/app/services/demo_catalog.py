"""Synthetic metadata only; no storage discovery, datasets or progress results."""

from backend.app.schemas.application import DemoCamera, DemoCatalog, DemoProject


def get_demo_catalog() -> DemoCatalog:
    return DemoCatalog(projects=tuple(
        DemoProject(
            id=f"synthetic-project-{project}",
            label_key="projectOne" if project == "a" else "projectTwo",
            cameras=tuple(
                DemoCamera(
                    id=f"synthetic-camera-{project}-{camera}",
                    label_key="cameraOne" if camera == 1 else "cameraTwo",
                    timezone="Europe/Berlin" if project == "a" else "Europe/Istanbul",
                )
                for camera in (1, 2)
            ),
        )
        for project in ("a", "b")
    ))
