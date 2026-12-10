from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    mode: Literal["synthetic-demo", "local-operator"] = "synthetic-demo"
    authentication: Literal["not-implemented"] = "not-implemented"
    engine_version: str


class DemoCamera(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    label_key: Literal["cameraOne", "cameraTwo"]
    timezone: str
    display_name: str | None = None


class DemoProject(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    label_key: Literal["projectOne", "projectTwo"]
    cameras: tuple[DemoCamera, ...]
    display_name: str | None = None


class DemoCatalog(BaseModel):
    mode: Literal["synthetic-demo", "local-operator"] = "synthetic-demo"
    projects: tuple[DemoProject, ...]
