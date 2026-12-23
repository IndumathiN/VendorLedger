"""
Reusable invoice label dictionary and matching helpers.

Fuzzy matching is deliberately conservative. Add aliases here as new invoice
formats are tested; do not add supplier-specific coordinates.
"""

import re
from difflib import SequenceMatcher

FIELD_LABELS = {
    "invoice_number": [
        "invoice no", "invoice number", "bill no", "bill number",
        "inv no", "inv number", "invoice #", "bill #", "document no",
        # Common OCR confusion: the letters in "No" can be read as "40".
        "bill 40",
    ],
    "invoice_date": [
        "invoice date", "bill date", "dated", "date of invoice",
        "document date",
    ],
    "vendor_gstin": [
        "supplier gstin", "seller gstin", "gstin", "gstin no",
        "gst no", "gstn no", "gst registration no",
    ],
    "buyer_gstin": [
        "buyer gstin", "customer gstin", "consignee gstin",
        "recipient gstin",
    ],
    "buyer_name": [
        "buyer name", "customer name", "bill to", "billed to",
        "consignee name", "ship to", "customer",
    ],
    "vendor_name": [
        "supplier name", "seller name", "vendor name",
        "supplier", "seller", "vendor",
    ],
    "total_amount": [
        "grand total", "total amount", "net amount", "net payable",
        "amount payable", "invoice total", "bill total",
    ],
}

# OCR occasionally confuses these characters. Keep the threshold conservative.
DEFAULT_FUZZY_THRESHOLD = 84


def normalize_label(text):
    """Lowercase text and remove punctuation/extra whitespace."""
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def similarity(a, b):
    """Return a 0-100 similarity score without requiring an external package."""
    return round(SequenceMatcher(None, normalize_label(a), normalize_label(b)).ratio() * 100)


def find_label_in_text(text, field_name, fuzzy_threshold=DEFAULT_FUZZY_THRESHOLD):
    """
    Find a field label inside an OCR block.

    Returns a dictionary with the matched alias, score, and raw-text end
    position when an exact match is found. Fuzzy matching is used only when
    the OCR block itself looks like a label, not when it contains a long
    sentence or a value.
    """
    if field_name not in FIELD_LABELS:
        return None

    raw = text or ""

    # Exact alias matching, allowing punctuation/spacing between words.
    for alias in sorted(FIELD_LABELS[field_name], key=len, reverse=True):
        words = [re.escape(part) for part in alias.split()]
        pattern = r"(?<![A-Za-z0-9])" + r"[\W_]+".join(words) + r"(?![A-Za-z0-9])"
        match = re.search(pattern, raw, re.IGNORECASE)
        if match:
            return {
                "alias": alias,
                "score": 100,
                "start": match.start(),
                "end": match.end(),
                "match_type": "exact",
            }

    # Fuzzy matching only for short, label-like blocks. This avoids matching
    # arbitrary invoice prose or a value-containing block as a label.
    normalized = normalize_label(raw)
    if not normalized or len(normalized.split()) > 5:
        return None

    best = None
    for alias in FIELD_LABELS[field_name]:
        score = similarity(normalized, alias)
        if best is None or score > best["score"]:
            best = {"alias": alias, "score": score}

    if best and best["score"] >= fuzzy_threshold:
        return {
            **best,
            "start": 0,
            "end": len(raw),
            "match_type": "fuzzy",
        }

    return None
