import json
import sys
from pathlib import Path

from google.cloud import vision
from google.protobuf.json_format import MessageToDict

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output" / "raw"


class VisionOCRError(RuntimeError):
    pass


def detect_with_google_vision(image_path):
    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    return detect_image_with_google_vision(image_path.read_bytes())


def detect_image_with_google_vision(image_bytes):
    client = vision.ImageAnnotatorClient()

    image = vision.Image(content=image_bytes)

    response = client.document_text_detection(image=image)

    if response.error.message:
        raise VisionOCRError(response.error.message)

    return MessageToDict(
        response._pb,
        preserving_proto_field_name=True
    )


def extract_with_google_vision(image_path):
    image_path = Path(image_path)
    raw_json = detect_with_google_vision(image_path)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_file = OUTPUT_DIR / f"{image_path.stem}.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(raw_json, file, indent=4, ensure_ascii=False)

    print("Google Vision OCR completed successfully.")
    print(f"Raw JSON saved: {output_file}")

    return output_file


if __name__ == "__main__":
    image_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else BASE_DIR / "invoices" / "annai.jpg"
    )

    extract_with_google_vision(image_path)