"""FR-OCR-002: immutable RGB crops, different geometry and bounded preprocessing."""

from dataclasses import replace
import pytest
from baufortschritt.core.config import TimestampRegion
from baufortschritt.core.ocr_config import Preprocessing
from baufortschritt.ingestion.errors import InventoryError
from baufortschritt.ingestion.frames import FrameData
from baufortschritt.timestamps.models import GrayImage
from baufortschritt.timestamps.roi import extract_grayscale
from baufortschritt.timestamps.preprocessing import preprocess


@pytest.mark.parametrize('width,height,x,y',[(320,60,17,5),(100,200,30,80),(640,100,400,40)])
def test_rgb_grayscale_crop_and_original_ownership(ocr_frame,width,height,x,y):
    image=FrameData(width,height,bytes([255,0,0])*width*height,rotation_ccw_degrees=90)
    frame=replace(ocr_frame,image=image)
    before=image.pixels
    crop=extract_grayscale(frame,TimestampRegion(x,y,10,10),max_pixels=1000)
    assert crop.width==crop.height==10 and crop.pixels==bytes([76])*100
    assert frame.image.pixels is before and frame.image.rotation_ccw_degrees==90


@pytest.mark.parametrize('region',[TimestampRegion(319,0,2,1),TimestampRegion(0,59,1,2)])
def test_invalid_bounds_rejected_without_clamping(ocr_frame,region):
    with pytest.raises(InventoryError): extract_grayscale(ocr_frame,region,max_pixels=1000)


@pytest.mark.parametrize('method',['grayscale','cubic','clahe','adaptive_gaussian','blackhat'])
def test_preprocessing_is_independent_and_preserves_input(method):
    image=GrayImage(40,40,bytes(range(200))*8)
    before=image.pixels
    output=preprocess(image,Preprocessing(method,scale=2),max_pixels=10000)
    assert output.width==output.height==80 and image.pixels is before
    if method=='adaptive_gaussian': assert set(output.pixels)<={0,255}


@pytest.mark.parametrize('settings',[Preprocessing('adaptive_gaussian'),Preprocessing('blackhat'),Preprocessing('clahe')])
def test_inappropriate_small_image_rejected(settings):
    with pytest.raises(InventoryError): preprocess(GrayImage(2,2,b'1234'),settings,max_pixels=1000)


def test_processed_pixels_cap_applies_before_resize(ocr_frame):
    with pytest.raises(InventoryError): preprocess(GrayImage(10,10,b'1'*100),Preprocessing(scale=8),max_pixels=100)
    with pytest.raises(InventoryError): extract_grayscale(ocr_frame,TimestampRegion(0,0,20,20),max_pixels=100)
