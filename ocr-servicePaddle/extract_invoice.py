
import json
import re
from pathlib import Path
from datetime import datetime

# ==================================================
# 1. FILE PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"

INPUT_JSON = RESULTS_DIR / "swarnasree_res.json"  # Change filename
OUTPUT_JSON = RESULTS_DIR / "structured_invoice.json"


# ==================================================
# 2. LOAD OCR JSON
# ==================================================

def load_ocr_data(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        data = data[0]

    if "res" in data and isinstance(data["res"], dict):
        data = data["res"]

    return data


# ==================================================
# 3. CONVERT OCR TEXT INTO POSITIONAL LINES
# ==================================================

def get_text_lines(data):

    texts = data.get("rec_texts", [])
    scores = data.get("rec_scores", [])
    polygons = data.get("dt_polys", [])

    records = []

    for i, text in enumerate(texts):

        text = str(text).strip()

        if not text:
            continue

        x = 0
        y = i * 30
        height = 20

        if i < len(polygons):

            polygon = polygons[i]

            xs = [p[0] for p in polygon]
            ys = [p[1] for p in polygon]

            x = sum(xs) / len(xs)
            y = sum(ys) / len(ys)
            height = max(1, max(ys) - min(ys))

        records.append({
            "text": text,
            "x": x,
            "y": y,
            "height": height,
            "score": scores[i] if i < len(scores) else None
        })

    records.sort(key=lambda r: r["y"])

    if not records:
        return []

    median_height = sorted(r["height"] for r in records)[
        len(records) // 2
    ]

    tolerance = max(8, median_height * 0.60)

    grouped = []

    for record in records:

        match = None

        for line in reversed(grouped):

            if abs(record["y"] - line["center_y"]) <= tolerance:
                match = line
                break

            if record["y"] - line["center_y"] > tolerance:
                break

        if match is None:

            grouped.append({
                "center_y": record["y"],
                "words": [record]
            })

        else:

            match["words"].append(record)

            match["center_y"] = sum(
                w["y"] for w in match["words"]
            ) / len(match["words"])

    lines = []

    for group in grouped:

        words = sorted(
            group["words"],
            key=lambda w: w["x"]
        )

        lines.append(
            " ".join(w["text"] for w in words)
        )

    return lines


# ==================================================
# 4. GENERAL HELPERS
# ==================================================

def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def get_all_text(lines):
    return "\n".join(lines)


def get_amounts(text):
    pattern = r"(?<![A-Z0-9])\d[\d,]*\.\d{2,3}(?!\d)"

    return [
        float(x.replace(",", ""))
        for x in re.findall(pattern, text)
    ]


# ==================================================
# 5. GST NUMBER
# ==================================================

def extract_gstin(text):

    pattern = (
        r"\b[0-9]{2}[A-Z]{5}[0-9]{4}"
        r"[A-Z][1-9A-Z]Z[0-9A-Z]\b"
    )

    match = re.search(pattern, text.upper())

    return match.group(0) if match else None


# ==================================================
# 6. VENDOR NAME
# ==================================================

def extract_vendor(lines):

    for line in lines[:12]:

        upper = line.upper()

        if "GST INVOICE" not in upper:
            continue

        # Search subsequent header lines.
        # Prefer the line containing the invoice header.
        for candidate in lines[:12]:

            if not re.search(
                r"\bINVOICE\s*NO\b",
                candidate,
                re.IGNORECASE
            ):
                continue

            name = re.split(
                r"\b(?:20\d{2}\s*[-/]\s*20\d{2}|INVOICE\s*NO|DATED)\b",
                candidate,
                flags=re.IGNORECASE
            )[0]

            name = clean(name)

            if name:
                return name

    # Do not guess a vendor if the header structure differs.
    return None


# ==================================================
# 7. INVOICE NUMBER
# ==================================================

def extract_invoice_number(lines):

    for i, line in enumerate(lines):

        if not re.search(
            r"\bINVOICE\s*(?:NO|NUMBER)\b",
            line,
            re.IGNORECASE
        ):
            continue

        # Check label line and nearby lines.
        for candidate in lines[i:i + 3]:

            # Remove date strings before searching.
            candidate = re.sub(
                r"\b\d{1,2}[-/][A-Za-z]{3}[-/]\d{2,4}\b",
                " ",
                candidate,
                flags=re.IGNORECASE
            )

            tokens = re.findall(
                r"\b[A-Z0-9][A-Z0-9/-]{3,}\b",
                candidate.upper()
            )

            for token in tokens:

                if token in {
                    "INVOICE", "DATED", "NUMBER",
                    "GSTIN", "GST", "DATE"
                }:
                    continue

                # Prefer identifiers containing both letters and digits.
                if re.search(r"[A-Z]", token) and re.search(r"\d", token):
                    return token

        return None

    return None


# ==================================================
# 8. BILL DATE
# ==================================================

def extract_date(text):

    patterns = [
        (r"\b\d{1,2}-[A-Za-z]{3}-\d{2,4}\b",
         ["%d-%b-%Y", "%d-%b-%y"]),

        (r"\b\d{1,2}-[A-Za-z]+-\d{4}\b",
         ["%d-%B-%Y"]),

        (r"\b\d{1,2}/\d{1,2}/\d{4}\b",
         ["%d/%m/%Y"]),

        (r"\b\d{1,2}-\d{1,2}-\d{4}\b",
         ["%d-%m-%Y"])
    ]

    for pattern, formats in patterns:

        match = re.search(pattern, text, re.IGNORECASE)

        if not match:
            continue

        value = match.group(0)

        for fmt in formats:

            try:
                return datetime.strptime(
                    value, fmt
                ).date().isoformat()

            except ValueError:
                pass

    return None


# ==================================================
# 9. AMOUNT FIELDS
# ==================================================

def find_labeled_amount(lines, label_pattern):

    for line in lines:

        if re.search(label_pattern, line, re.IGNORECASE):

            amounts = get_amounts(line)

            if amounts:
                return amounts[-1]

    return None


def extract_amount_fields(lines):

    subtotal = None
    cgst = None
    sgst = None
    round_off = None
    total = None
    total_tax = None

    for line in lines:

        upper = line.upper()
        amounts = get_amounts(line)

        if not amounts:
            continue

        if "OUTPUT CGST" in upper:
            cgst = amounts[-1]

        elif "OUTPUT SGST" in upper:
            sgst = amounts[-1]

        elif "ROUNDED OFF" in upper or "ROUND OFF" in upper:
            round_off = amounts[-1]

        elif re.match(r"^\s*TOTAL\b", upper):
            total = amounts[-1]

        elif re.match(r"^\s*TOTAL\s*:", upper):
            total_tax = amounts[-1]

    # Find standalone taxable subtotal, not the final total.
    for line in lines:

        if re.fullmatch(r"\s*\d[\d,]*\.\d{2,3}\s*", line):

            amount = get_amounts(line)

            if amount:
                subtotal = amount[-1]
                break

    # Prefer the amount from the invoice's final Total row.
    if total is None:
        total = find_labeled_amount(
            lines,
            r"\b(?:GRAND\s*TOTAL|NET\s*AMOUNT|TOTAL\s*AMOUNT)\b"
        )

    # Tax summary table: Total tax amount is the last figure
    # in the row beginning with "Total:" after the main item table.
    for line in lines:

        if re.search(r"^TOTAL\s*:", line, re.IGNORECASE):

            amounts = get_amounts(line)

            if len(amounts) >= 4:
                total_tax = amounts[-1]

    return {
        "subtotal": subtotal,
        "cgst": cgst,
        "sgst": sgst,
        "roundOff": round_off,
        "totalTax": total_tax,
        "totalAmount": total
    }


# ==================================================
# 10. ITEM TABLE CANDIDATES
# ==================================================

def extract_items(lines):

    items = []

    for line in lines:

        # Item rows in this invoice contain an HSN code.
        match = re.match(
            r"^\s*(\d+)\s+(.+?)\s+(\d{8})\s+(.+)$",
            line
        )

        if not match:
            continue

        item_number = int(match.group(1))
        before_hsn = clean(match.group(2))
        after_hsn = clean(match.group(4))

        # Last number before HSN is the printed MRP.
        prefix_amounts = get_amounts(before_hsn)

        mrp = prefix_amounts[-1] if prefix_amounts else None

        item_name = before_hsn

        if prefix_amounts:
            item_name = re.sub(
                r"\s+\d[\d,]*\.\d{2,3}\s*$",
                "",
                item_name
            )

        # Identify rate/quantity/unit patterns after HSN.
        unit_matches = list(re.finditer(
            r"(\d[\d,]*(?:\.\d{2,3})?)\s*/?\s*(nos|pcs|kg|kgs|ltr|litre)\b",
            after_hsn,
            re.IGNORECASE
        ))

        values = [
            float(m.group(1).replace(",", ""))
            for m in unit_matches
        ]

        quantity = None
        unit_price = None
        marginal_rate = None
        unit = None

        if len(values) >= 3:

            marginal_rate = values[0]
            quantity = values[1]
            unit_price = values[2]

            unit = unit_matches[1].group(2).lower()

        elif len(values) == 2:

            quantity = values[0]
            unit_price = values[1]

            unit = unit_matches[0].group(2).lower()

        all_amounts = get_amounts(after_hsn)

        # Last monetary amount on the item row.
        amount = all_amounts[-1] if all_amounts else None

        items.append({
            "itemNumber": item_number,
            "itemName": item_name,
            "mrp": mrp,
            "marginalRateCandidate": marginal_rate,
            "quantity": quantity,
            "unit": unit,
            "unitPrice": unit_price,
            "amount": amount,
            "hsn": match.group(3),
            "needsReview": (
                quantity is None or
                unit_price is None or
                amount is None
            )
        })

    return items


# ==================================================
# 11. MAIN
# ==================================================

def main():

    if not INPUT_JSON.exists():
        raise FileNotFoundError(
            f"Input JSON not found: {INPUT_JSON}"
        )

    data = load_ocr_data(INPUT_JSON)

    lines = get_text_lines(data)

    full_text = get_all_text(lines)

    invoice = {
        "vendorNameCandidate": extract_vendor(lines),
        "gstNumber": extract_gstin(full_text),
        "invoiceNumber": extract_invoice_number(lines),
        "billDate": extract_date(full_text),
        **extract_amount_fields(lines),
        "items": extract_items(lines),
        "rawTextLines": lines,
        "warnings": []
    }

    # Flag fields that require manual verification.
    required_fields = [
        "vendorNameCandidate",
        "gstNumber",
        "invoiceNumber",
        "billDate",
        "totalAmount"
    ]

    for field in required_fields:

        if invoice.get(field) is None:
            invoice["warnings"].append(
                f"{field} could not be confidently extracted."
            )

    for item in invoice["items"]:

        if item["needsReview"]:
            invoice["warnings"].append(
                f"Item {item['itemNumber']} requires verification."
            )

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(invoice, f, indent=4, ensure_ascii=False)

    print(json.dumps(invoice, indent=4, ensure_ascii=False))

    print("\nSaved:", OUTPUT_JSON)


if __name__ == "__main__":
    main()
