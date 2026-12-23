import logging
from io import BytesIO

from fastapi import FastAPI, File, HTTPException, UploadFile
from google.api_core.exceptions import GoogleAPICallError
from google.auth.exceptions import GoogleAuthError
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from google_vision_ocr import VisionOCRError
from main import process_invoice_bytes


logger = logging.getLogger(__name__)
app = FastAPI()

MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP", "GIF", "BMP", "TIFF"}


def validate_image(content):
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty")
    try:
        with Image.open(BytesIO(content)) as image:
            if image.format not in SUPPORTED_FORMATS:
                raise HTTPException(status_code=415, detail="Unsupported image format")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise HTTPException(status_code=413, detail="Image dimensions are too large")
            image.verify()
        with Image.open(BytesIO(content)) as image:
            image.load()
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError,
            Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=415, detail="Invalid or unsupported image") from exc


@app.post("/api/extract-invoice")
async def extract_invoice_endpoint(file: UploadFile = File(...)):
    try:
        try:
            content = await file.read(MAX_IMAGE_BYTES + 1)
        finally:
            await file.close()
        if len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="Image exceeds the 10 MB limit")
        await run_in_threadpool(validate_image, content)
        return await run_in_threadpool(process_invoice_bytes, content)
    except HTTPException:
        raise
    except GoogleAuthError as exc:
        logger.exception("Google Cloud authentication failed")
        raise HTTPException(status_code=503, detail="OCR service is unavailable") from exc
    except (GoogleAPICallError, VisionOCRError) as exc:
        logger.exception("Google Vision OCR failed")
        raise HTTPException(status_code=502, detail="OCR processing failed") from exc
    except Exception as exc:
        logger.exception("Unexpected invoice processing failure")
        raise HTTPException(status_code=500, detail="Invoice processing failed") from exc
