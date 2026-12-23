import argparse
import json
from pathlib import Path

from copilotVersion import extract_invoice
from google_vision_ocr import (
    VisionOCRError,
    detect_image_with_google_vision,
    detect_with_google_vision,
)
from normalize_google_vision import normalize_google_vision


def process_invoice(image_path):
    image_path = Path(image_path)
    raw_data = detect_with_google_vision(image_path)
    normalized_data = normalize_google_vision(raw_data, str(image_path))
    return extract_invoice(normalized_data)


def process_invoice_bytes(image_bytes):
    raw_data = detect_image_with_google_vision(image_bytes)
    normalized_data = normalize_google_vision(raw_data, "uploaded-image")
    if not any(
        word.get("text", "").strip()
        for page in normalized_data["pages"]
        for block in page.get("blocks", [])
        for word in block.get("words", [])
    ):
        raise VisionOCRError("No readable text detected in the image")
    return extract_invoice(normalized_data)


def main():
    parser = argparse.ArgumentParser(
        description="Extract invoice details from an image using Google Cloud Vision."
    )
    parser.add_argument("image", type=Path, help="path to the invoice image")
    args = parser.parse_args()
    print(json.dumps(process_invoice(args.image), indent=4, ensure_ascii=True))


if __name__ == "__main__":
    main()
