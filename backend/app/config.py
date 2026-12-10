"""Application settings, separate from camera profiles and deployment secrets."""

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class ApplicationSettings:
    environment: str = "development"

    def __post_init__(self) -> None:
        if self.environment not in {"development", "test"}:
            raise ValueError("Only development and test modes are supported by this scaffold")

    @classmethod
    def from_environment(cls) -> "ApplicationSettings":
        return cls(environment=os.environ.get("BAUFORTSCHRITT_ENV", "development"))
