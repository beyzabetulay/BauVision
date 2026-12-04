"""Independent configurable transformations of small immutable grayscale crops."""

from baufortschritt.core.ocr_config import Preprocessing
from baufortschritt.ingestion.errors import InventoryError, ErrorCode
from baufortschritt.timestamps.models import GrayImage
from baufortschritt.timestamps.roi import image_libraries


def preprocess(image: GrayImage, settings: Preprocessing, *, max_pixels: int) -> GrayImage:
    if not isinstance(image,GrayImage) or not isinstance(settings,Preprocessing): raise InventoryError(ErrorCode.OCR_INPUT)
    width,height=image.width*settings.scale,image.height*settings.scale
    if width*height>max_pixels: raise InventoryError(ErrorCode.RESOURCE_LIMIT)
    cv2,np=image_libraries()
    value=np.frombuffer(image.pixels,dtype=np.uint8).reshape(image.height,image.width)
    try:
        if settings.scale!=1:
            value=cv2.resize(value,(width,height),interpolation=cv2.INTER_CUBIC)
        if settings.method=='clahe':
            if min(width,height)<settings.tile_size: raise InventoryError(ErrorCode.OCR_INPUT)
            value=cv2.createCLAHE(clipLimit=settings.clip_limit,tileGridSize=(settings.tile_size,settings.tile_size)).apply(value)
        elif settings.method=='adaptive_gaussian':
            if min(width,height)<settings.block_size: raise InventoryError(ErrorCode.OCR_INPUT)
            value=cv2.adaptiveThreshold(value,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,settings.block_size,settings.constant)
        elif settings.method=='blackhat':
            if min(width,height)<settings.kernel_size: raise InventoryError(ErrorCode.OCR_INPUT)
            kernel=cv2.getStructuringElement(cv2.MORPH_RECT,(settings.kernel_size,settings.kernel_size))
            value=cv2.morphologyEx(value,cv2.MORPH_BLACKHAT,kernel)
        return GrayImage(width,height,value.tobytes())
    except cv2.error:
        raise InventoryError(ErrorCode.OCR_INPUT) from None


def encode_png(image: GrayImage) -> bytes:
    cv2,np=image_libraries()
    try:
        ok,encoded=cv2.imencode('.png',np.frombuffer(image.pixels,dtype=np.uint8).reshape(image.height,image.width))
        if not ok: raise InventoryError(ErrorCode.OCR_ENCODING)
        return encoded.tobytes()
    except cv2.error: raise InventoryError(ErrorCode.OCR_ENCODING) from None
