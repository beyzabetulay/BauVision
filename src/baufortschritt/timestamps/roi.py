"""Crops in coded-image coordinates, never silently clamped or autorotated."""

from baufortschritt.core.config import TimestampRegion
from baufortschritt.ingestion.frames import DecodedFrame
from baufortschritt.ingestion.errors import InventoryError, ErrorCode
from baufortschritt.timestamps.models import GrayImage


def image_libraries():
    try:
        import cv2
        import numpy as np
        return cv2,np
    except ImportError:
        raise InventoryError(ErrorCode.OCR_DEPENDENCY) from None


def extract_grayscale(frame: DecodedFrame, roi: TimestampRegion, *, max_pixels: int) -> GrayImage:
    if not isinstance(frame,DecodedFrame) or not isinstance(roi,TimestampRegion) or type(max_pixels)is not int or max_pixels<1:
        raise InventoryError(ErrorCode.OCR_INPUT)
    image=frame.image
    if roi.x+roi.width>image.width or roi.y+roi.height>image.height:
        raise InventoryError(ErrorCode.OCR_INPUT)
    if roi.width*roi.height>max_pixels: raise InventoryError(ErrorCode.RESOURCE_LIMIT)
    cv2,np=image_libraries()
    rgb=np.frombuffer(image.pixels,dtype=np.uint8).reshape(image.height,image.width,3)
    gray=cv2.cvtColor(rgb[roi.y:roi.y+roi.height,roi.x:roi.x+roi.width],cv2.COLOR_RGB2GRAY)
    return GrayImage(roi.width,roi.height,gray.tobytes())
