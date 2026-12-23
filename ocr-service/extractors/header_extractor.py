
import re
from datetime import datetime
from difflib import get_close_matches


DATE_PATTERN = re.compile(
    r"\b\d{1,2}[-/.](?:\d{1,2}|Jan|Feb|Mar|Apr|May|Jun|"
    r"Jul|Aug|Sep|Oct|Nov|Dec)[-/.]\d{2,4}\b",
    re.IGNORECASE
)

GSTIN_PATTERN = re.compile(
    r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]Z[A-Z0-9]\b",
    re.IGNORECASE
)

INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
    "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
    "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh",
    "Lakshadweep", "Puducherry"
]

GST_STATE_CODES = {
    "01": "Jammu and Kashmir",
    "02": "Himachal Pradesh",
    "03": "Punjab",
    "04": "Chandigarh",
    "05": "Uttarakhand",
    "06": "Haryana",
    "07": "Delhi",
    "08": "Rajasthan",
    "09": "Uttar Pradesh",
    "10": "Bihar",
    "11": "Sikkim",
    "12": "Arunachal Pradesh",
    "13": "Nagaland",
    "14": "Manipur",
    "15": "Mizoram",
    "16": "Tripura",
    "17": "Meghalaya",
    "18": "Assam",
    "19": "West Bengal",
    "20": "Jharkhand",
    "21": "Odisha",
    "22": "Chhattisgarh",
    "23": "Madhya Pradesh",
    "24": "Gujarat",
    "26": "Dadra and Nagar Haveli and Daman and Diu",
    "27": "Maharashtra",
    "29": "Karnataka",
    "30": "Goa",
    "31": "Lakshadweep",
    "32": "Kerala",
    "33": "Tamil Nadu",
    "34": "Puducherry",
    "35": "Andaman and Nicobar Islands",
    "36": "Telangana",
    "37": "Andhra Pradesh",
    "38": "Ladakh"
}


def normalize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def flatten_tokens(layout):
    tokens = []

    for line in layout:
        for token in line["tokens"]:
            tokens.append({
                **token,
                "line_number": line["line_number"]
            })

    return sorted(
        tokens,
        key=lambda t: (t["center_y"], t["x1"])
    )


def find_table_start(layout):
    """
    Find actual table-heading coordinates.

    Do not use the first token of the entire reconstructed line.
    An address can share a reconstructed line with table headings.
    """
    anchors = {
        "particulars",
        "description",
        "description of goods"
    }

    positions = []

    for line in layout:
        for token in line["tokens"]:
            text = normalize(token["text"])

            if text in anchors:
                positions.append(token["y1"])

    return min(positions) if positions else float("inf")


def make_result(value, source_tokens, method, needs_review=False):
    if not source_tokens:
        return None

    return {
        "value": value,
        "source_text": [t["text"] for t in source_tokens],
        "source_coordinates": [
            {
                "x1": t["x1"],
                "y1": t["y1"],
                "x2": t["x2"],
                "y2": t["y2"]
            }
            for t in source_tokens
        ],
        "ocr_confidence": round(
            sum(t["confidence"] for t in source_tokens)
            / len(source_tokens),
            3
        ),
        "extraction_method": method,
        "needs_review": needs_review
    }


def find_label_token(tokens, aliases, max_y):
    for token in tokens:
        if token["y1"] >= max_y:
            continue

        token_text = normalize(token["text"])

        for alias in aliases:
            if normalize(alias) in token_text:
                return token

    return None


def clean_value(text):
    return text.strip().lstrip(" :.-\t").strip()


def value_after_colon(label_token):
    text = label_token["text"]

    if ":" not in text:
        return None

    value = clean_value(text.split(":", 1)[1])

    return value if value else None


def is_label_text(text):
    value = normalize(text)

    label_words = [
        "bill no", "bill date", "invoice no",
        "invoice date", "dated", "payment terms",
        "delivery terms", "gst no", "gstin",
        "state code", "state name"
    ]

    return any(word in value for word in label_words)


def find_value_right(label_token, tokens, max_y):
    """
    Find a value immediately to the right of a label.

    Supports labels and values on the same horizontal line.
    """
    candidates = []

    for token in tokens:
        if token is label_token:
            continue

        if token["y1"] >= max_y:
            continue

        if is_label_text(token["text"]):
            continue

        horizontal_gap = token["x1"] - label_token["x2"]

        vertical_difference = abs(
            token["center_y"] - label_token["center_y"]
        )

        # Allow slight overlap because OCR boxes may overlap.
        if not (-15 <= horizontal_gap <= 180):
            continue

        if vertical_difference > 20:
            continue

        score = (
            max(0, horizontal_gap)
            + vertical_difference * 2
            + abs(min(0, horizontal_gap)) * 0.5
        )

        candidates.append((score, token))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])

    return candidates[0][1]


def horizontal_overlap(a, b):
    overlap = max(
        0,
        min(a["x2"], b["x2"]) - max(a["x1"], b["x1"])
    )

    smaller_width = min(
        a["x2"] - a["x1"],
        b["x2"] - b["x1"]
    )

    if smaller_width <= 0:
        return 0

    return overlap / smaller_width


def find_value_below(label_token, tokens, max_y):
    candidates = []

    for token in tokens:
        if token is label_token:
            continue

        if token["y1"] <= label_token["y2"]:
            continue

        if token["y1"] >= max_y:
            continue

        if is_label_text(token["text"]):
            continue

        vertical_gap = token["y1"] - label_token["y2"]

        overlap = horizontal_overlap(label_token, token)

        center_distance = abs(
            token["center_x"] - label_token["center_x"]
        )

        if overlap >= 0.20 or center_distance <= 35:
            score = vertical_gap + center_distance * 0.35
            candidates.append((score, token))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])

    return candidates[0][1]


def parse_date(value):
    value = clean_value(value)
    value = re.sub(r"^[^0-9A-Za-z]+", "", value)

    formats = [
        "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y",
        "%d-%m-%y", "%d/%m/%y", "%d.%m.%y",
        "%d-%b-%Y", "%d/%b/%Y",
        "%d-%b-%y", "%d/%b/%y",
        "%d-%B-%Y", "%d-%B-%y"
    ]

    for date_format in formats:
        try:
            return datetime.strptime(
                value, date_format
            ).date().isoformat()
        except ValueError:
            continue

    return None


def extract_labeled_field(aliases, tokens, max_y, field_type=None):
    label = find_label_token(tokens, aliases, max_y)

    if label is None:
        return None

    # 1. Value embedded in the label token.
    inline_value = value_after_colon(label)

    if inline_value:
        parsed = parse_date(inline_value) if field_type == "date" else inline_value

        if parsed:
            return make_result(
                parsed,
                [label],
                "inline_label_value"
            )

    # 2. Value to the right of the label.
    value_token = find_value_right(label, tokens, max_y)

    if value_token is not None:
        value = clean_value(value_token["text"])

        parsed = parse_date(value) if field_type == "date" else value

        if parsed:
            return make_result(
                parsed,
                [label, value_token],
                "same_line_right_of_label"
            )

    # 3. Value below the label.
    value_token = find_value_below(label, tokens, max_y)

    if value_token is not None:
        value = clean_value(value_token["text"])

        parsed = parse_date(value) if field_type == "date" else value

        if parsed:
            return make_result(
                parsed,
                [label, value_token],
                "same_column_below_label"
            )

    return None


def extract_vendor_name(layout):
    candidates = []

    for line in layout:
        for token in line["tokens"]:
            text = token["text"].strip()

            if token["x1"] >= 350:
                continue

            if "invoice" in text.lower() or "gst" in text.lower():
                continue

            # Remove financial year and following text.
            value = re.sub(
                r"\s*[-–—]?\s*\(?\s*(?:from|for)\b.*$",
                "",
                text,
                flags=re.IGNORECASE
            ).strip(" -()")

            value = re.sub(
                r"\b20\d{2}\s*[-/]\s*20\d{2}\b",
                "",
                value
            ).strip(" -()")

            if len(value) < 5:
                continue

            if re.search(r"\d{3,}", value):
                continue

            candidates.append((token["y1"], token, value))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])

    _, token, value = candidates[0]

    return make_result(
        value,
        [token],
        "top_header_vendor_name",
        needs_review=True
    )


def extract_gstin(tokens):
    for token in tokens:
        match = GSTIN_PATTERN.search(token["text"])

        if match:
            return make_result(
                match.group(0).upper(),
                [token],
                "gstin_pattern_match"
            )

    return None


def find_state(tokens, gstin_result):
    """
    Identify state from printed state text or GSTIN state code.
    """
    all_text = " ".join(token["text"] for token in tokens)
    normalized_text = normalize(all_text)

    for state in INDIAN_STATES:
        if normalize(state) in normalized_text:
            return state

    # Handles small OCR spelling errors such as Tami Nadu.
    words = normalized_text.split()

    for state in INDIAN_STATES:
        state_words = normalize(state).split()

        if len(state_words) == 2:
            for index in range(len(words) - 1):
                candidate = " ".join(words[index:index + 2])

                match = get_close_matches(
                    candidate,
                    [normalize(state)],
                    n=1,
                    cutoff=0.82
                )

                if match:
                    return state

    if gstin_result:
        gstin = gstin_result["value"]
        return GST_STATE_CODES.get(gstin[:2])

    return None




def extract_vendor_place(layout):
    import re

    tokens = flatten_tokens(layout)

    if not tokens:
        return None

    known_states = [
        "Tamil Nadu", "Karnataka", "Kerala", "Andhra Pradesh",
        "Telangana", "Maharashtra", "Gujarat", "Delhi",
        "Uttar Pradesh", "West Bengal", "Rajasthan",
        "Madhya Pradesh", "Punjab", "Haryana", "Bihar",
        "Odisha", "Goa", "Puducherry"
    ]

    def clean_address_part(value):
        value = str(value).strip()

        # Remove common address prefixes.
        value = re.sub(
            r"^(?:address|add|no|door no)\s*[:.]?\s*",
            "",
            value,
            flags=re.IGNORECASE
        )

        # Remove a six-digit PIN or OCR-misread PIN such as S07004.
        value = re.sub(r"[-,\s]*[A-Z]?\d{5,6}\s*$", "", value, flags=re.I)

        value = re.sub(r"^[^A-Za-z]+", "", value)
        value = re.sub(r"[^A-Za-z .'-]+$", "", value)

        return re.sub(r"\s+", " ", value).strip(" .,-")

    def is_not_district(value):
        value_lower = value.lower().strip()

        if value_lower in ("india", "ind"):
            return True

        if any(
            value_lower == state.lower()
            for state in known_states
        ):
            return True

        # Exclude street/locality descriptions.
        excluded_words = (
            "road", "street", "main", "nagar",
            "colony", "street", "floor", "door",
            "building", "market"
        )

        if any(word in value_lower.split() for word in excluded_words):
            return True

        return False

    # Stop before the buyer's address or the invoice table.
    cutoff_y = float("inf")

    for token in tokens:
        text = token["text"].lower().strip()

        if re.search(r"\b(?:particulars|description|item description)\b", text):
            cutoff_y = min(cutoff_y, token["y1"])

        if re.search(r"\b(?:buyer|consignee|name\s*:)\b", text):
            cutoff_y = min(cutoff_y, token["y1"])

    header_tokens = [
        token for token in tokens
        if token["y1"] < cutoff_y
    ]

    # Keep likely vendor address tokens and exclude unrelated fields.
    address_tokens = []

    for token in header_tokens:
        text = token["text"].strip()
        lower = text.lower()

        if token["x1"] > 430:
            continue

        if "@" in text:
            continue

        if re.search(r"\b\d{10}\b", text):
            continue

        if any(
            label in lower
            for label in (
                "gst no", "gstin", "bill no", "bill date",
                "invoice no", "invoice date", "payment terms",
                "phone", "mobile", "email", "fssai",
                "state & code"
            )
        ):
            continue

        address_tokens.append(token)

    # First preference: city/district immediately before a six-digit PIN.
    for token in address_tokens:
        text = token["text"]

        match = re.search(
            r"([A-Za-z][A-Za-z .'-]{2,}?)\s*[-,]\s*\d{6}\b",
            text
        )

        if match:
            candidate = clean_address_part(match.group(1))

            if candidate and not is_not_district(candidate):
                return make_result(
                    candidate,
                    [token],
                    "district_before_pin",
                    needs_review=False
                )

    # Second preference: inspect comma-separated address parts,
    # starting with the last part of each address token.
    for token in reversed(address_tokens):
        parts = re.split(r"[,|]", token["text"])

        for part in reversed(parts):
            candidate = clean_address_part(part)

            if not candidate:
                continue

            if is_not_district(candidate):
                continue

            # Avoid returning a complete street address.
            if len(candidate.split()) > 3:
                continue

            if len(candidate) < 3:
                continue

            return make_result(
                candidate,
                [token],
                "district_from_address",
                needs_review=True
            )

    return None




def extract_bill_number(layout):
    import re

    tokens = flatten_tokens(layout)

    if not tokens:
        return None

    label_pattern = re.compile(
        r"\b(?:bill|invoice|inv)\s*(?:no|number|#)(?:\.|\b)",
        re.IGNORECASE
    )

    date_pattern = re.compile(
        r"^\d{1,2}[-/. ]"
        r"(?:\d{1,2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[-/. ]\d{2,4}$",
        re.IGNORECASE
    )

    def clean_value(value):
        value = str(value).strip()
        value = re.sub(r"^[\s:#=\-]+", "", value)
        return value.strip(" ,;")

    def is_valid_bill_number(value):
        value = clean_value(value)

        if not value or len(value) > 30:
            return False

        if date_pattern.fullmatch(value):
            return False

        if re.fullmatch(r"\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}", value):
            return False

        if re.fullmatch(r"\d{10,}", value):
            return False

        # Must contain at least one digit.
        if not re.search(r"\d", value):
            return False

        return bool(
            re.fullmatch(r"[A-Z0-9][A-Z0-9./_-]{2,29}", value, re.I)
            or re.fullmatch(r"\d{3,12}", value)
        )

    labels = [
        token for token in tokens
        if label_pattern.search(token["text"])
    ]

    if not labels:
        return None

    candidates = []

    for label in labels:

        # ------------------------------------------------
        # PRIORITY 1: Value immediately to the right
        # Example:
        # Bill No.     :ST/1242/26-27
        # ------------------------------------------------
        right_tokens = []

        for token in tokens:
            if token is label:
                continue

            vertical_difference = abs(
                token["center_y"] - label["center_y"]
            )

            horizontal_gap = token["x1"] - label["x2"]

            if horizontal_gap < -10 or horizontal_gap > 100:
                continue

            if vertical_difference > 18:
                continue

            value = clean_value(token["text"])

            if is_valid_bill_number(value):
                score = (
                    vertical_difference * 2
                    + max(0, horizontal_gap)
                )

                right_tokens.append((score, token, value))

        if right_tokens:
            right_tokens.sort(key=lambda item: item[0])

            score, source_token, value = right_tokens[0]

            candidates.append((
                0,
                value,
                source_token,
                "value_right_of_label"
            ))

        # ------------------------------------------------
        # PRIORITY 2: Value in the same OCR token
        # ------------------------------------------------
        match = label_pattern.search(label["text"])

        inline_value = clean_value(
            label["text"][match.end():]
        )

        if is_valid_bill_number(inline_value):
            candidates.append((
                1,
                inline_value,
                label,
                "inline_value"
            ))

        # ------------------------------------------------
        # PRIORITY 3: Value directly below the label
        # Only allow a short vertical distance.
        # This prevents table amounts being selected.
        # ------------------------------------------------
        below_tokens = []

        for token in tokens:
            if token is label:
                continue

            vertical_gap = token["y1"] - label["y2"]

            if vertical_gap < -3 or vertical_gap > 35:
                continue

            horizontal_distance = abs(
                token["center_x"] - label["center_x"]
            )

            if horizontal_distance > 65:
                continue

            value = clean_value(token["text"])

            if is_valid_bill_number(value):
                score = (
                    max(0, vertical_gap) * 2
                    + horizontal_distance
                )

                below_tokens.append((score, token, value))

        if below_tokens:
            below_tokens.sort(key=lambda item: item[0])

            score, source_token, value = below_tokens[0]

            candidates.append((
                100 + score,
                value,
                source_token,
                "value_below_label"
            ))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])

    _, bill_number, source_token, method = candidates[0]

    return make_result(
        bill_number,
        [source_token],
        method,
        needs_review=False
    )


def extract_invoice_date(layout):
    import re
    from datetime import datetime

    tokens = flatten_tokens(layout)

    label_pattern = re.compile(
        r"\b(?:bill\s*date|invoice\s*date|dated)\b",
        re.IGNORECASE
    )

    date_pattern = re.compile(
        r"\b\d{1,2}[-/. ]"
        r"(?:\d{1,2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
        r"[-/. ]\d{2,4}\b",
        re.IGNORECASE
    )

    def parse_date(text):
        match = date_pattern.search(text)

        if not match:
            return None

        value = match.group(0).strip()

        formats = [
            "%d-%b-%Y", "%d-%b-%y",
            "%d-%B-%Y", "%d-%B-%y",
            "%d-%m-%Y", "%d-%m-%y",
            "%d/%m/%Y", "%d/%m/%y",
            "%d.%m.%Y", "%d.%m.%y"
        ]

        for fmt in formats:
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                continue

        return None

    labels = [
        token for token in tokens
        if label_pattern.search(token["text"])
    ]

    candidates = []

    for label in labels:

        # Value directly below the date heading.
        for token in tokens:
            if token is label:
                continue

            vertical_gap = token["y1"] - label["y2"]

            if vertical_gap < -5 or vertical_gap > 110:
                continue

            horizontal_distance = abs(
                token["center_x"] - label["center_x"]
            )

            if horizontal_distance > 110:
                continue

            parsed = parse_date(token["text"])

            if parsed:
                score = (
                    max(0, vertical_gap)
                    + horizontal_distance * 0.6
                )

                candidates.append((
                    score, parsed, token, "date_below_label"
                ))

        # Value on the same line, to the right of the label.
        for token in tokens:
            if token is label:
                continue

            vertical_difference = abs(
                token["center_y"] - label["center_y"]
            )

            horizontal_gap = token["x1"] - label["x2"]

            if horizontal_gap < -15 or horizontal_gap > 180:
                continue

            if vertical_difference > 22:
                continue

            parsed = parse_date(token["text"])

            if parsed:
                score = (
                    100
                    + vertical_difference
                    + max(0, horizontal_gap) * 0.2
                )

                candidates.append((
                    score, parsed, token, "date_right_of_label"
                ))

        # Date embedded in the same OCR token as its label.
        match = label_pattern.search(label["text"])

        if match:
            parsed = parse_date(label["text"][match.end():])

            if parsed:
                candidates.append((
                    0, parsed, label, "date_inline"
                ))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0])

    _, date_value, source_token, method = candidates[0]

    return make_result(
        date_value,
        [source_token],
        method,
        needs_review=False
    )

def extract_header(layout):
    tokens = flatten_tokens(layout)

    table_y = find_table_start(layout)

    header_tokens = [
        token for token in tokens
        if token["y1"] < table_y
    ]

    vendor_name = extract_vendor_name(layout)

    invoice_number = extract_bill_number(layout)

    invoice_date = extract_invoice_date(layout)

    gstin = extract_gstin(header_tokens)

    place = extract_vendor_place(layout)

    return {
        "vendor_name": vendor_name,
        "bill_number": invoice_number,
        "bill_date": invoice_date,
        "gst_number": gstin,
        "place": place
    }
