"""Configured timestamp evidence, never verified camera timestamps."""

from baufortschritt.timestamps.models import Candidate, FrameEvidence, RecognitionAttempt
from baufortschritt.timestamps.recognition import TimestampRecognizer, RecognitionConsumer
from baufortschritt.timestamps.tesseract import TesseractBackend, TesseractConfig

__all__=['Candidate','FrameEvidence','RecognitionAttempt','TimestampRecognizer','RecognitionConsumer','TesseractBackend','TesseractConfig']
