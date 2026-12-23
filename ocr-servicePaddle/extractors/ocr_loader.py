
import json
from dataclasses import dataclass
from pathlib import Path
from statistics import median


@dataclass
class OCRToken:
    text: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def center_x(self):
        return (self.x1 + self.x2) / 2

    @property
    def center_y(self):
        return (self.y1 + self.y2) / 2

    @property
    def width(self):
        return self.x2 - self.x1

    @property
    def height(self):
        return self.y2 - self.y1


def find_ocr_result(data):
    """
    Finds the dictionary containing rec_texts in PaddleOCR JSON.
    Supports both a direct result dictionary and nested result JSON.
    """
    if isinstance(data, dict):
        if "rec_texts" in data:
            return data

        for value in data.values():
            found = find_ocr_result(value)
            if found:
                return found

    elif isinstance(data, list):
        for item in data:
            found = find_ocr_result(item)
            if found:
                return found

    return None


def get_box_coordinates(box):
    """
    Supports:
    1. [x1, y1, x2, y2]
    2. Polygon coordinates [[x, y], [x, y], ...]
    """
    if len(box) == 4 and not isinstance(box[0], (list, tuple)):
        return (
            float(box[0]),
            float(box[1]),
            float(box[2]),
            float(box[3])
        )

    xs = [float(point[0]) for point in box]
    ys = [float(point[1]) for point in box]

    return min(xs), min(ys), max(xs), max(ys)


def load_ocr_json(json_path):
    json_path = Path(json_path)

    with json_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    result = find_ocr_result(data)

    if result is None:
        raise ValueError("Could not find rec_texts in the OCR JSON.")

    texts = result.get("rec_texts", [])
    scores = result.get("rec_scores", [])
    boxes = result.get("rec_boxes")

    # Some PaddleOCR outputs provide polygons instead of rec_boxes.
    if boxes is None:
        boxes = result.get("rec_polys", result.get("dt_polys"))

    if not boxes:
        raise ValueError("OCR JSON does not contain rec_boxes or polygons.")

    if not scores:
        scores = [0.0] * len(texts)

    if not (len(texts) == len(scores) == len(boxes)):
        raise ValueError(
            f"Mismatch: texts={len(texts)}, "
            f"scores={len(scores)}, boxes={len(boxes)}"
        )

    tokens = []

    for text, score, box in zip(texts, scores, boxes):
        if not str(text).strip():
            continue

        x1, y1, x2, y2 = get_box_coordinates(box)

        tokens.append(
            OCRToken(
                text=str(text).strip(),
                confidence=float(score),
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2
            )
        )

    return tokens


def get_typical_text_height(tokens):
    heights = [token.height for token in tokens if token.height > 0]
    return median(heights) if heights else 10.0
