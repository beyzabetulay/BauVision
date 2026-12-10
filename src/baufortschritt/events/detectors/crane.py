"""FR-EVT-002: provisional configured red-mast evidence, never completion."""

from dataclasses import asdict, dataclass
import math
from pathlib import Path
import time
import tomllib

from baufortschritt.events.models import Analysis, EventError, ObservationState, digest


@dataclass(frozen=True)
class CraneConfig:
    schema_version: int = 1
    roi: tuple[float, float, float, float] = (0.25, 0.1, 0.5, 0.9)
    hue_low: tuple[int, int] = (0, 10)
    hue_high: tuple[int, int] = (170, 179)
    saturation: tuple[int, int] = (100, 255)
    brightness: tuple[int, int] = (40, 255)
    bands: int = 6
    band_ratio: float = 0.01
    present_ratio: float = 0.01
    absent_ratio: float = 0.003
    present_bands: int = 3
    absent_bands: int = 2
    median_min: float = 35
    median_max: float = 245
    contrast_min: float = 15

    def __post_init__(self):
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise EventError('invalid_detector_configuration')
        for name in ('roi', 'hue_low', 'hue_high', 'saturation', 'brightness'):
            object.__setattr__(self, name, tuple(getattr(self, name)))
        if (len(self.roi) != 4 or any(type(v) not in (int, float) or not math.isfinite(v) for v in self.roi)
                or not 0 <= self.roi[0] < self.roi[2] <= 1 or not 0 <= self.roi[1] < self.roi[3] <= 1):
            raise EventError('invalid_detector_roi')
        for pair, maximum in [(self.hue_low, 179), (self.hue_high, 179), (self.saturation, 255), (self.brightness, 255)]:
            if len(pair) != 2 or any(type(v) is not int for v in pair) or not 0 <= pair[0] <= pair[1] <= maximum:
                raise EventError('invalid_detector_threshold')
        if any(type(v) is not int for v in (self.bands, self.present_bands, self.absent_bands)) or not 1 <= self.present_bands <= self.bands <= 64 or not 0 <= self.absent_bands < self.present_bands:
            raise EventError('invalid_band_configuration')
        values = (self.band_ratio, self.present_ratio, self.absent_ratio, self.median_min, self.median_max, self.contrast_min)
        if any(type(v) not in (int, float) or not math.isfinite(v) for v in values):
            raise EventError('invalid_detector_threshold')
        if not (0 < self.band_ratio <= 1 and 0 <= self.absent_ratio < self.present_ratio <= 1
                and 0 <= self.median_min < self.median_max <= 255 and 0 <= self.contrast_min <= 255):
            raise EventError('invalid_detector_threshold')

    @property
    def sha256(self):
        return digest(asdict(self))


def load_crane_config(path: Path) -> CraneConfig:
    try:
        with path.open('rb') as handle:
            raw = handle.read(65537)
        if len(raw) > 65536:
            raise ValueError()
        return CraneConfig(**tomllib.loads(raw.decode()))
    except (OSError, ValueError, TypeError):
        raise EventError('invalid_detector_configuration') from None


class CraneDetector:
    identifier = 'configured-red-crane-mast'
    version = '1.0.0'
    observation_types = ('CRANE_MAST_VISIBILITY',)
    event_types = ('CRANE_MAST_FIRST_VISIBLE',)

    def __init__(self, config: CraneConfig):
        self.config = config

    @property
    def configuration_sha256(self):
        return self.config.sha256

    @property
    def parameters(self):
        return asdict(self.config)

    def measure(self, rgb):
        import cv2
        import numpy as np
        cfg = self.config
        if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3:
            raise EventError('invalid_rgb_image')
        h, w = rgb.shape[:2]
        x1, y1 = int(cfg.roi[0]*w), int(cfg.roi[1]*h)
        x2, y2 = math.ceil(cfg.roi[2]*w), math.ceil(cfg.roi[3]*h)
        if x2 <= x1 or y2-y1 < cfg.bands:
            raise EventError('roi_too_small')
        # Preserve masters and channel order; process only the configured crop.
        hsv = cv2.cvtColor(rgb[y1:y2, x1:x2], cv2.COLOR_RGB2HSV)
        lo = cv2.inRange(hsv, (cfg.hue_low[0], cfg.saturation[0], cfg.brightness[0]),
                         (cfg.hue_low[1], cfg.saturation[1], cfg.brightness[1]))
        hi = cv2.inRange(hsv, (cfg.hue_high[0], cfg.saturation[0], cfg.brightness[0]),
                         (cfg.hue_high[1], cfg.saturation[1], cfg.brightness[1]))
        mask = cv2.bitwise_or(lo, hi)
        ratios = [float(np.count_nonzero(b)/b.size) for b in np.array_split(mask, cfg.bands)]
        values = hsv[:, :, 2]
        features = dict(red_ratio=float(np.count_nonzero(mask)/mask.size),
                        band_ratios=ratios, supported_bands=sum(r >= cfg.band_ratio for r in ratios),
                        median_brightness=float(np.median(values)),
                        brightness_contrast=float(np.percentile(values, 95)-np.percentile(values, 5)),
                        roi_pixels=[x1, y1, x2, y2])
        return features, mask

    def analyze(self, rgb, *, visibility_reviewed=False):
        if type(visibility_reviewed) is not bool:
            raise EventError('invalid_visibility_review')
        tick = time.monotonic()
        f, _ = self.measure(rgb)
        cfg = self.config
        reasons = []
        visible = cfg.median_min <= f['median_brightness'] <= cfg.median_max and f['brightness_contrast'] >= cfg.contrast_min
        if not visible:
            state = ObservationState.UNKNOWN
            reasons.append('visibility_insufficient')
        elif f['red_ratio'] >= cfg.present_ratio and f['supported_bands'] >= cfg.present_bands:
            state = ObservationState.PRESENT
            reasons.append('configured_red_vertical_support')
        elif f['red_ratio'] <= cfg.absent_ratio and f['supported_bands'] <= cfg.absent_bands:
            state = ObservationState.ABSENT if visibility_reviewed else ObservationState.UNKNOWN
            reasons.append('reviewed_visibility_absence_candidate' if visibility_reviewed else 'weak_negative_not_absence')
        else:
            state = ObservationState.UNKNOWN
            reasons.append('ambiguous_color_support')
        reasons.append('camera_specific_provisional_method')
        return Analysis(state, dict(f, visibility_reviewed=visibility_reviewed), tuple(reasons), time.monotonic()-tick)
