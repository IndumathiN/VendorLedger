import json
import re
from pathlib import Path

from invoice_labels import FIELD_LABELS, find_label_in_text

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "output" / "normalized" / "invoice-01.json"
OUTPUT_DIR = BASE_DIR / "output" / "extracted"

FIELD_PATTERNS = {
    "invoice_number": r"\b[A-Z0-9][A-Z0-9/-]{3,}\b",
    "invoice_date": (
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"
        r"|\b\d{1,2}[- ](?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[- ]\d{2,4}\b"
    ),
    "vendor_gstin": r"\b[0-9A-Z]{15}\b",
    "buyer_gstin": r"\b[0-9A-Z]{15}\b",
    "total_amount": r"(?<!\d)(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{1,3}(?!\d)",
}


def load_ocr_data():
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_box(block):
    points = block.get("bounding_box", [])
    if not points:
        return None

    xs = [point["x"] for point in points]
    ys = [point["y"] for point in points]

    return {
        "left": min(xs),
        "right": max(xs),
        "top": min(ys),
        "bottom": max(ys),
        "center_x": sum(xs) / len(xs),
        "center_y": sum(ys) / len(ys),
        "width": max(xs) - min(xs),
        "height": max(ys) - min(ys),
    }


def get_box_from_points(points):
    """Calculate a bounding box from OCR word coordinates."""
    if not points:
        return None

    xs = [p["x"] for p in points]
    ys = [p["y"] for p in points]

    return {
        "left": min(xs),
        "right": max(xs),
        "top": min(ys),
        "bottom": max(ys),
        "center_x": sum(xs) / len(xs),
        "center_y": sum(ys) / len(ys),
        "width": max(xs) - min(xs),
        "height": max(ys) - min(ys),
    }



def build_items(data):
    """
    Flatten Google Vision OCR blocks into paragraph-level items.
    Preserves original block and paragraph indexes and coordinates.
    """
    items = []

    for page_number, page in enumerate(data.get("pages", [])):
        for block in page.get("blocks", []):

            words = block.get("words", [])
            block_index = block.get("block_index")

            if words:
                # Group words by their paragraph index.
                paragraphs = {}

                for word in words:
                    paragraph_id = word.get("paragraph_index")

                    if paragraph_id is None:
                        paragraph_id = 0

                    paragraphs.setdefault(
                        paragraph_id, []
                    ).append(word)

                for paragraph_id, paragraph_words in sorted(
                    paragraphs.items()
                ):
                    paragraph_words.sort(
                        key=lambda w: w.get("word_index", 0)
                    )

                    text = " ".join(
                        w.get("text", "").strip()
                        for w in paragraph_words
                        if w.get("text", "").strip()
                    )

                    points = [
                        point
                        for word in paragraph_words
                        for point in word.get("bounding_box", [])
                    ]

                    if not text or not points:
                        continue

                    xs = [p["x"] for p in points]
                    ys = [p["y"] for p in points]

                    box = {
                        "left": min(xs),
                        "right": max(xs),
                        "top": min(ys),
                        "bottom": max(ys),
                        "center_x": sum(xs) / len(xs),
                        "center_y": sum(ys) / len(ys),
                        "width": max(xs) - min(xs),
                        "height": max(ys) - min(ys),
                    }

                    confidences = [
                        w["confidence"]
                        for w in paragraph_words
                        if w.get("confidence") is not None
                    ]

                    confidence = (
                        sum(confidences) / len(confidences)
                        if confidences
                        else block.get("confidence")
                    )

                    items.append({
                        "text": text,
                        "confidence": confidence,
                        "block_index": block_index,
                        "paragraph_index": paragraph_id,
                        "page_index": paragraph_words[0].get(
                            "page_index", page_number
                        ),
                        "bounding_box": points,
                        "box": box,
                    })

            else:
                # Fallback when word-level data is unavailable.
                text = (block.get("text") or "").strip()
                points = block.get("bounding_box", [])

                if not text or not points:
                    continue

                xs = [p["x"] for p in points]
                ys = [p["y"] for p in points]

                box = {
                    "left": min(xs),
                    "right": max(xs),
                    "top": min(ys),
                    "bottom": max(ys),
                    "center_x": sum(xs) / len(xs),
                    "center_y": sum(ys) / len(ys),
                    "width": max(xs) - min(xs),
                    "height": max(ys) - min(ys),
                }

                items.append({
                    "text": text,
                    "confidence": block.get("confidence"),
                    "block_index": block_index,
                    "paragraph_index": None,
                    "page_index": page_number,
                    "bounding_box": points,
                    "box": box,
                })

    return items

import re


# Labels used to identify invoice fields.
# These are general aliases, not vendor-specific rules.
CANDIDATE_LABELS = {
    "invoice_number": [
        "invoice no",
        "invoice number",
        "bill no",
        "bill number",
        "voucher no",
    ],
    "invoice_date": [
        "invoice date",
        "bill date",
        "dated",
    ],
    "buyer_name": [
        "buyer",
        "buyer bill to",
        "bill to",
        "billed to",
        "customer name",
        "party name",
    ],
    "vendor_gstin": [
        "gstin",
        "gstin uin",
        "gst no",
        "gst number",
    ],
}

# Broad pattern for collecting possible monetary values.
# This stage collects values; it does not decide which is the total.
AMOUNT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:₹|INR|Rs\.?)?\s*"
    r"(\d{1,3}(?:,\d{2,3})*(?:\.\d{1,3})?"
    r"|\d+(?:\.\d{1,3})?)"
    r"(?![A-Za-z0-9])",
    re.IGNORECASE
)


def normalize_candidate_label(text):
    """Normalize OCR text for label matching."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def find_candidate_label(text, aliases):
    """Return the matching label alias, if present."""
    normalized_text = normalize_candidate_label(text)

    for alias in aliases:
        normalized_alias = normalize_candidate_label(alias)

        if (
            normalized_text == normalized_alias
            or normalized_text.startswith(normalized_alias + " ")
        ):
            return alias

    return None


def is_nearby_candidate(label_item, candidate_item):
    """
    Check whether a candidate is reasonably close to a label.

    Supports values to the right or below a label.
    Coordinates are supporting evidence, not final proof.
    """
    label_box = label_item["box"]
    candidate_box = candidate_item["box"]

    # Same block: separate paragraphs may contain label and value.
    if (
        label_item["block_index"] == candidate_item["block_index"]
        and label_item["paragraph_index"]
        != candidate_item["paragraph_index"]
    ):
        return True, "same_block"

    # Candidate is to the right of the label.
    vertical_overlap = (
        candidate_box["bottom"] >= label_box["top"] - 8
        and candidate_box["top"] <= label_box["bottom"] + 8
    )

    horizontal_gap = candidate_box["left"] - label_box["right"]

    if vertical_overlap and 0 <= horizontal_gap <= 350:
        return True, "same_line"

    # Candidate is immediately below the label.
    vertical_gap = candidate_box["top"] - label_box["bottom"]

    horizontal_overlap = (
        candidate_box["right"] >= label_box["left"] - 30
        and candidate_box["left"] <= label_box["right"] + 150
    )

    if (
        0 <= vertical_gap <= 70
        and horizontal_overlap
    ):
        return True, "below"

    return False, None


def collect_field_candidates(items):
    """
    Collect possible field values from paragraph-level OCR items.

    Does not select a final value.
    """
    candidates = {
        field: [] for field in CANDIDATE_LABELS
    }

    for label_item in items:

        label_text = label_item["text"]

        for field, aliases in CANDIDATE_LABELS.items():

            matched_alias = find_candidate_label(
                label_text, aliases
            )

            if not matched_alias:
                continue

            for value_item in items:

                if value_item is label_item:
                    continue

                nearby, association = is_nearby_candidate(
                    label_item, value_item
                )

                if not nearby:
                    continue

                value_text = value_item["text"].strip()

                if not value_text:
                    continue

                candidates[field].append({
                    "value": value_text,
                    "label": label_text,
                    "label_alias": matched_alias,
                    "source_text": value_text,
                    "source_block_index": value_item["block_index"],
                    "source_paragraph_index": value_item[
                        "paragraph_index"
                    ],
                    "label_block_index": label_item["block_index"],
                    "label_paragraph_index": label_item[
                        "paragraph_index"
                    ],
                    "association_type": association,
                    "ocr_confidence": value_item["confidence"],
                    "coordinates": value_item["box"],
                })

    # Collect every possible amount across the document.
    amount_candidates = []

    for item in items:
        for match in AMOUNT_PATTERN.finditer(item["text"]):
            amount_candidates.append({
                "value": match.group(1),
                "source_text": item["text"],
                "source_block_index": item["block_index"],
                "source_paragraph_index": item[
                    "paragraph_index"
                ],
                "ocr_confidence": item["confidence"],
                "coordinates": item["box"],
            })

    candidates["total_amount"] = amount_candidates

    return candidates

# def build_items(data):
#     """Flatten blocks while retaining page, block, confidence and geometry."""
#     items = []

#     for page_number, page in enumerate(data.get("pages", [])):
#         for block in page.get("blocks", []):
#             text = (block.get("text") or "").strip()
#             box = get_box(block)

#             if not text or not box:
#                 continue

#             items.append({
#                 "text": text,
#                 "confidence": block.get("confidence"),
#                 "block_index": block.get("block_index"),
#                 "page_index": block.get("page_index", page_number),
#                 "bounding_box": block.get("bounding_box", []),
#                 "box": box,
#             })

#     return items


def _vertical_gap(a, b):
    return max(0, b["top"] - a["bottom"], a["top"] - b["bottom"])


def _same_line(a, b):
    overlap = max(0, min(a["bottom"], b["bottom"]) - max(a["top"], b["top"]))
    shorter_height = max(1, min(a["height"], b["height"]))
    overlap_ratio = overlap / shorter_height
    center_distance = abs(a["center_y"] - b["center_y"])

    return overlap_ratio >= 0.30 or center_distance <= max(
        8, min(a["height"], b["height"])
    )


def _extract_pattern(text, pattern):
    if not pattern:
        return text.strip(" \t:;,.")
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(0) if match else None


def _candidate_score(label_item, candidate_item, relation):
    a = label_item["box"]
    b = candidate_item["box"]

    horizontal_distance = max(0, b["left"] - a["right"])
    vertical_distance = abs(b["center_y"] - a["center_y"])

    # Same-line candidates are preferred. A value directly below is next.
    relation_penalty = {"same_line": 0, "same_column": 40, "nearby_above": 60, "next_line": 80}.get(relation, 100)
    return relation_penalty + vertical_distance + horizontal_distance * 0.15


def associate_label_value(
    data,
    field_name,
    value_pattern=None,
    max_vertical_distance_ratio=0.06,
    fuzzy_threshold=84,
):
    """
    Locate a known label and find a matching value in the same block,
    another block on the same line, or a nearby following line.

    Geometry is used only to associate the label with its value. No fixed
    page coordinates or supplier-specific positions are used.
    """
    items = build_items(data)
    candidates = []

    for label_item in items:
        label_match = find_label_in_text(
            label_item["text"],
            field_name,
            fuzzy_threshold=fuzzy_threshold,
        )
        if not label_match:
            continue

        raw_tail = label_item["text"][label_match["end"]:]
        inline_value = _extract_pattern(raw_tail, value_pattern)

        if inline_value:
            candidates.append({
                "value": inline_value,
                "source_text": [label_item["text"]],
                "source_block_indices": [label_item["block_index"]],
                "source_coordinates": [label_item["bounding_box"]],
                "ocr_confidence": label_item["confidence"],
                "label_alias": label_match["alias"],
                "label_match_type": label_match["match_type"],
                "association_type": "same_block",
                "association_score": 0,
            })

        # Nearby OCR blocks are considered only on the same page.
        page_items = [
            item for item in items
            if item["page_index"] == label_item["page_index"]
            and item is not label_item
        ]

        for value_item in page_items:
            a = label_item["box"]
            b = value_item["box"]
            same_line = _same_line(a, b)
            gap = _vertical_gap(a, b)

            # Scale the allowed next-line distance to the page height.
            page = data["pages"][label_item["page_index"]]
            page_height = page.get("height", 1000)
            max_gap = max(18, page_height * max_vertical_distance_ratio)

            horizontal_overlap = not (
                b["right"] < a["left"] or b["left"] > a["right"]
            )
            horizontal_gap = max(0, b["left"] - a["right"], a["left"] - b["right"])

            below_label = (
                b["center_y"] > a["center_y"]
                and gap <= max_gap
                and (horizontal_overlap or horizontal_gap <= page.get("width", 1000) * 0.08)
            )
            above_label = (
                b["center_y"] < a["center_y"]
                and gap <= max_gap
                and (horizontal_overlap or horizontal_gap <= page.get("width", 1000) * 0.08)
            )
            same_column = (
                horizontal_overlap
                and gap <= max_gap
                and not same_line
            )

            if not (same_line or below_label or above_label or same_column):
                continue

            # Same-line values can be horizontally adjacent or overlapping.
            # Do not accept a candidate far to the left of its label.
            if same_line and b["center_x"] < a["center_x"] - a["width"] * 0.5:
                continue

            value = _extract_pattern(value_item["text"], value_pattern)
            if not value:
                continue

            if same_line:
                relation = "same_line"
            elif same_column:
                relation = "same_column"
            elif below_label:
                relation = "next_line"
            else:
                relation = "nearby_above"
            score = _candidate_score(label_item, value_item, relation)

            candidates.append({
                "value": value,
                "source_text": [label_item["text"], value_item["text"]],
                "source_block_indices": [
                    label_item["block_index"],
                    value_item["block_index"],
                ],
                "source_coordinates": [
                    label_item["bounding_box"],
                    value_item["bounding_box"],
                ],
                "ocr_confidence": value_item["confidence"],
                "label_alias": label_match["alias"],
                "label_match_type": label_match["match_type"],
                "association_type": relation,
                "association_score": score,
            })

    if not candidates:
        return None

    # Keep the closest association. If multiple labels produce candidates,
    # the best spatial association wins; all provenance is retained.
    return min(candidates, key=lambda item: item["association_score"])


def _field_result(data, field_name):
    pattern = FIELD_PATTERNS.get(field_name)
    result = associate_label_value(
        data,
        field_name,
        value_pattern=pattern,
    )

    if not result:
        return None

    value = result["value"]
    validation = {"status": "not_checked"}

    if field_name in ("vendor_gstin", "buyer_gstin"):
        cleaned = re.sub(r"[^A-Z0-9]", "", value.upper())
        validation = {
            "status": "format_valid" if re.fullmatch(r"[0-9A-Z]{15}", cleaned) else "invalid",
            "note": "Format check only; this does not verify the GSTIN against an official registry.",
        }
        value = cleaned

    if field_name == "invoice_date":
        validation = {"status": "candidate_found", "note": "Calendar-date validation will be added next."}

    return {
        "value": value,
        "source_text": result["source_text"],
        "source_block_indices": result["source_block_indices"],
        "source_coordinates": result["source_coordinates"],
        "ocr_confidence": result["ocr_confidence"],
        "label_alias": result["label_alias"],
        "label_match_type": result["label_match_type"],
        "association_type": result["association_type"],
        "validation": validation,
        "needs_review": True,
    }


def get_lines(data):
    lines = []
    for item in build_items(data):
        for line in item["text"].splitlines():
            line = line.strip()
            if line:
                lines.append({
                    "text": line,
                    "confidence": item["confidence"],
                    "block_index": item["block_index"],
                })
    return lines


def extract_amount_candidates(lines):
    candidates = []
    amount_pattern = r"(?<!\d)(\d{1,3}(?:,\d{3})*\.\d{1,3}|\d+\.\d{1,3})(?!\d)"

    for item in lines:
        for value in re.findall(amount_pattern, item["text"]):
            candidates.append({
                "value": value.replace(",", ""),
                "source_text": item["text"],
                "confidence": item["confidence"],
                "block_index": item["block_index"],
            })

    return candidates


def extract_header(data):
    extracted_fields = {
        field: _field_result(data, field)
        for field in (
            "invoice_number",
            "invoice_date",
            "vendor_gstin",
            "buyer_gstin",
            "total_amount",
        )
    }

    lines = get_lines(data)

    return {
        "engine": "GOOGLE_VISION",
        "input_image": data.get("input_image"),
        "header": extracted_fields,
        "amount_candidates": extract_amount_candidates(lines),
        "review_required": True,
        "extraction_method": "LABEL_FIRST_WITH_CONTEXTUAL_ASSOCIATION",
    }


def main():
    data = load_ocr_data()

    result = extract_header(data)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_file = OUTPUT_DIR / "invoice-header.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=4, ensure_ascii=False)

    print("Label-first extraction completed.")
    print(f"Output saved: {output_file}")
    print(json.dumps(result["header"], indent=4, ensure_ascii=False))


# if __name__ == "__main__":
#     main()


# if __name__ == "__main__":
#     data = load_ocr_data()

#     # STEP 1: Inspect original OCR JSON structure
#     print("\n========== ORIGINAL BLOCK STRUCTURE ==========")

#     for block in data["pages"][0]["blocks"]:
#         if block.get("block_index") in [6, 9]:

#             print("\nBLOCK INDEX:", block.get("block_index"))
#             print("AVAILABLE KEYS:", list(block.keys()))
#             print("FULL BLOCK DATA:")
#             print(block)

#     # STEP 2: Test build_items()
#     print("\n========== PARAGRAPH OUTPUT ==========")

#     items = build_items(data)

#     for item in items:
#         if item.get("block_index") in [2, 3, 6, 8, 9, 13]:
#             print(
#                 item.get("block_index"),
#                 item.get("paragraph_index"),
#                 repr(item.get("text")),
#                 item.get("box")
#             )


if __name__ == "__main__":
    data = load_ocr_data()

    items = build_items(data)

    candidates = collect_field_candidates(items)

    for field, field_candidates in candidates.items():

        print("\n==========", field.upper(), "==========")

        for candidate in field_candidates:
            print(candidate)


