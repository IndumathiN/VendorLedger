
import re
from statistics import median

DESCRIPTION_HEADINGS = (
    "particulars",
    "description",
    "description of goods",
    "item description",
    "product description",
)

STOP_WORDS = (
    "sub total",
    "subtotal",
    "grand total",
    "taxable value",
    "cgst",
    "sgst",
    "igst",
    "cess",
    "round off",
    "roundoff",
    "amount in words",
    "bank details",
    "total",
)

OTHER_COLUMN_HEADINGS = (
    "sr no",
    "sl no",
    "s no",
    "mrp",
    "hsn",
    "gst",
    "qty",
    "quantity",
    "rate",
    "price",
    "amount",
    "total",
    "unit",
    "discount",
)

def flatten_layout(layout):
    """Convert the line-based layout into a flat token list."""
    tokens = []

    for line in layout:
        for token in line.get("tokens", []):
            tokens.append(token)

    return sorted(
        tokens,
        key=lambda token: (
            token["center_y"],
            token["x1"]
        )
    )

def normalize_text(value):
    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    return re.sub(r"\s+", " ", value).strip()

def get_description_heading(tokens):
    """Find the OCR token that identifies the item description column."""

    for token in tokens:
        text = normalize_text(token["text"])

        if any(
            heading == text or heading in text
            for heading in DESCRIPTION_HEADINGS
        ):
            return token

    return None

def get_description_column_boundary(tokens, heading):
    """
    Find the next column heading to the right of the description heading.
    This helps avoid capturing quantity, HSN, rate and amount values.
    """

    possible_columns = []

    for token in tokens:
        if token is heading:
            continue

        text = normalize_text(token["text"])

        if text not in OTHER_COLUMN_HEADINGS:
            continue

        # It must be to the right of the description heading.
        if token["center_x"] <= heading["center_x"]:
            continue

        # It should be at approximately the same vertical position.
        if abs(token["center_y"] - heading["center_y"]) > 25:
            continue

        possible_columns.append(token)

    if possible_columns:
        next_column = min(
            possible_columns,
            key=lambda token: token["center_x"]
        )

        return next_column["x1"]

    # Fallback when the next column heading is not recognized.
    return heading["x2"] + 180

def group_item_tokens_into_rows(tokens):
    """Group tokens having approximately the same vertical position."""

    if not tokens:
        return []

    heights = [
        token["y2"] - token["y1"]
        for token in tokens
        if token["y2"] > token["y1"]
    ]

    typical_height = median(heights) if heights else 12
    tolerance = max(5, typical_height * 0.65)

    sorted_tokens = sorted(
        tokens,
        key=lambda token: token["center_y"]
    )

    rows = []

    for token in sorted_tokens:
        matching_row = None

        for row in rows:
            average_y = sum(
                item["center_y"] for item in row
            ) / len(row)

            if abs(token["center_y"] - average_y) <= tolerance:
                matching_row = row
                break

        if matching_row is None:
            rows.append([token])
        else:
            matching_row.append(token)

    for row in rows:
        row.sort(key=lambda token: token["x1"])

    rows.sort(
        key=lambda row: min(token["center_y"] for token in row)
    )

    return rows

def is_stop_row(row, description_left, description_right):
    """Check whether the description column has reached the totals section."""

    row_text = " ".join(
        token["text"] for token in row
        if description_left <= token["center_x"] < description_right
    )

    normalized = normalize_text(row_text)

    return any(
        normalize_text(stop_word) in normalized
        for stop_word in STOP_WORDS
    )

def is_unwanted_item_token(text):
    text = str(text).strip()

    if not text:
        return True

    normalized = normalize_text(text)

    # Ignore serial numbers and numeric-only values.
    if re.fullmatch(r"[\d.,/-]+", text):
        return True

    # Ignore common table labels.
    if normalized in OTHER_COLUMN_HEADINGS:
        return True

    return False

def make_item_result(item_text, source_tokens, needs_review=False):
    confidences = [
        token.get("confidence", 0.0)
        for token in source_tokens
    ]

    coordinates = [
        {
            "x1": round(token["x1"], 1),
            "y1": round(token["y1"], 1),
            "x2": round(token["x2"], 1),
            "y2": round(token["y2"], 1),
        }
        for token in source_tokens
    ]

    return {
        "value": item_text,
        "source_text": [
            token["text"] for token in source_tokens
        ],
        "source_coordinates": coordinates,
        "ocr_confidence": round(
            sum(confidences) / len(confidences), 3
        ) if confidences else 0.0,
        "extraction_method": "description_column_row_grouping",
        "needs_review": needs_review,
    }

def extract_items(layout):
    tokens = flatten_layout(layout)

    if not tokens:
        return {
            "items": [],
            "needs_review": True,
            "message": "No OCR tokens were found."
        }

    heading = get_description_heading(tokens)

    if heading is None:
        return {
            "items": [],
            "needs_review": True,
            "message": "Could not identify the item description heading."
        }

    description_right = get_description_column_boundary(
        tokens,
        heading
    )

    # Allow some space to the left of the heading because item descriptions
    # may start before the heading's left edge in different invoice layouts.
    description_left = max(0, heading["x1"] - 100)

    # Only consider tokens below the table heading.
    table_tokens = [
        token for token in tokens
        if token["y1"] > heading["y2"]
    ]

    rows = group_item_tokens_into_rows(table_tokens)

    extracted_items = []

    for row in rows:

        # Stop when the description column reaches tax/total information.
        if is_stop_row(
            row,
            description_left,
            description_right
        ):
            break

        description_tokens = [
            token for token in row
            if description_left <= token["center_x"] < description_right
            and not is_unwanted_item_token(token["text"])
        ]

        if not description_tokens:
            continue

        item_text = " ".join(
            token["text"].strip()
            for token in description_tokens
        )

        item_text = re.sub(r"\s+", " ", item_text).strip(" -:|")

        if not item_text:
            continue

        # Ignore rows that contain only common invoice labels.
        normalized = normalize_text(item_text)

        if any(
            normalized == normalize_text(heading_text)
            for heading_text in OTHER_COLUMN_HEADINGS
        ):
            continue

        extracted_items.append(
            make_item_result(
                item_text,
                description_tokens,
                needs_review=False
            )
        )

    return {
        "items": extracted_items,
        "needs_review": len(extracted_items) == 0,
        "message": (
            "Items extracted."
            if extracted_items
            else "No item descriptions were detected. Manual review required."
        )
    }