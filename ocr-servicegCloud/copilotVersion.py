import argparse
import json
import re
import statistics
import sys
import warnings
from datetime import datetime
from pathlib import Path

from header_extraction import build_items
from invoice_labels import find_label_in_text


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "output" / "normalized" / "mani.json"
DATE = re.compile(
    r"\b\d{1,2}\s*[-/]\s*(?:\d{1,2}|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
    r"\s*[-/]\s*(?:\d{4}|\d{2})\b", re.I
)
GSTIN = re.compile(r"\b\d{2}[A-Z0-9]{13}\b", re.I)
INVOICE_NUMBER = re.compile(r"\b(?=[A-Z0-9/-]*\d)[A-Z0-9][A-Z0-9/-]{1,}\b", re.I)
AMOUNT = re.compile(r"(?<![\w.-])\d[\d,]*\.\d{1,3}(?![\w])")


def _words(page):
    words = []
    for block in page.get("blocks", []):
        for word in block.get("words", []):
            points = word.get("bounding_box", [])
            if not points or not word.get("text", "").strip():
                continue
            xs = [p["x"] for p in points]
            ys = [p["y"] for p in points]
            words.append({
                "text": word["text"].strip(),
                "left": min(xs), "right": max(xs),
                "top": min(ys), "bottom": max(ys),
                "y": (min(ys) + max(ys)) / 2,
            })
    return words


def _page_skew(page):
    slopes = []
    for block in page.get("blocks", []):
        paragraphs = {}
        for word in block.get("words", []):
            if word.get("bounding_box"):
                paragraphs.setdefault(word.get("paragraph_index", 0), []).append(word)
        for paragraph in paragraphs.values():
            words = _words({"blocks": [{"words": paragraph}]})
            for first, second in zip(words, words[1:]):
                dx = (second["left"] + second["right"] - first["left"] - first["right"]) / 2
                if dx >= 15:
                    slope = (second["y"] - first["y"]) / dx
                    if abs(slope) <= 0.12:
                        slopes.append(slope)
    return statistics.median(slopes) if slopes else 0


def _aligned_y(word, skew):
    return word["y"] - skew * (word["left"] + word["right"]) / 2


def _format_date(value):
    if not value:
        return None
    normalized = re.sub(r"\s*[-/]\s*", "/", value)
    year_format = "%Y" if len(normalized.rsplit("/", 1)[-1]) == 4 else "%y"
    for month_format in ("%m", "%b"):
        try:
            parsed = datetime.strptime(normalized, f"%d/{month_format}/{year_format}")
        except ValueError:
            continue
        return parsed.strftime("%d/%m/%Y")
    warnings.warn(f"Invalid invoice date: {value}", stacklevel=2)
    return None


def _line_word_groups(words, skew):
    lines = []
    for word in sorted(words, key=lambda item: _aligned_y(item, skew)):
        y = _aligned_y(word, skew)
        height = word["bottom"] - word["top"]
        line = next((
            group for group in lines
            if abs(y - statistics.median(_aligned_y(item, skew) for item in group))
            <= max(2, min(height, min(item["bottom"] - item["top"] for item in group)) * 0.6)
        ), None)
        if line is None:
            lines.append([word])
        else:
            line.append(word)
    return [sorted(line, key=lambda item: item["left"]) for line in lines]


def _ordered_line_words(words, skew):
    return [word for line in _line_word_groups(words, skew) for word in line]


def _field(items, field, pattern, page_height):
    candidates = []
    for label in items:
        match = find_label_in_text(label["text"], field, fuzzy_threshold=101)
        if not match:
            continue
        label_box = label["box"]
        if label_box["top"] > page_height * 0.4:
            continue
        inline = pattern.search(label["text"][match["end"]:])
        if inline:
            candidates.append((label_box["top"], 0, inline.group()))
        for item in items:
            if item is label or item["page_index"] != label["page_index"]:
                continue
            box = item["box"]
            value = pattern.search(item["text"])
            if not value:
                continue
            dy = box["center_y"] - label_box["center_y"]
            same_line = abs(dy) <= max(8, label_box["height"], box["height"])
            right_gap = box["left"] - label_box["right"]
            if same_line and 0 <= right_gap <= page_height * 0.2:
                score = 1 + right_gap / page_height
            elif (0 < dy <= page_height * 0.035
                  and abs(box["left"] - label_box["left"]) <= page_height * 0.04):
                score = 2 + dy / page_height
            else:
                continue
            candidates.append((label_box["top"], score, value.group()))
    if not candidates:
        return None
    return min(candidates, key=lambda candidate: (candidate[0], candidate[1]))[2]


def _vendor_name(page):
    height = page["height"]
    lines = []
    for block in page.get("blocks", []):
        block_lines = []
        for word in sorted(_words({"blocks": [block]}), key=lambda w: (w["y"], w["left"])):
            if word["top"] > height * 0.25:
                continue
            line = next((line for line in block_lines if abs(line[0]["y"] - word["y"]) <= 4), None)
            if line is None:
                block_lines.append([word])
            else:
                line.append(word)
        lines.extend(block_lines)
    for line in sorted(lines, key=lambda line: min(word["top"] for word in line)):
        line.sort(key=lambda word: word["left"])
        if line[0]["left"] > page["width"] * 0.4:
            continue
        text = " ".join(word["text"] for word in line)
        if re.search(r"\b(page|invoice|bill|gst|tax|date|dated|buyer|duplicate|transporter|copy)\b", text, re.I):
            continue
        text = re.split(r"\s+\d{4}\s*[-/]\s*\d{4}\b", text)[0]
        text = text.strip(" ,:-")
        if re.search(r"[A-Za-z]{2}", text) and not re.search(r"\d", text):
            return text
    return None


def _seller_header_lines(page, vendor_name):
    if not vendor_name:
        return [], False
    normalized_name = re.sub(r"[^a-z0-9]", "", vendor_name.lower())
    skew = _page_skew(page)
    lines = []
    for block in page.get("blocks", []):
        for line in _line_word_groups(_words({"blocks": [block]}), skew):
            lines.append({
                "text": " ".join(word["text"] for word in line),
                "top": min(_aligned_y(word, skew) for word in line),
                "left": min(word["left"] for word in line),
            })
    header = sorted(
        (line for line in lines
         if line["top"] < page["height"] * 0.35 and line["left"] < page["width"] * 0.4),
        key=lambda line: (line["top"], line["left"]),
    )
    seller_left = None
    seller_lines = []
    for line in header:
        text = line["text"]
        if seller_left is None:
            if normalized_name not in re.sub(r"[^a-z0-9]", "", text.lower()):
                continue
            seller_left = line["left"]
        if abs(line["left"] - seller_left) > page["width"] * 0.15:
            continue
        if re.search(r"\b(?:buyer|customer|consignee|bill\s+to|ship\s+to)\b|^\s*name\s*:",
                     text, re.I):
            return seller_lines, True
        seller_lines.append(text)
    return seller_lines, False


def _vendor_place(page, vendor_name):
    lines, _ = _seller_header_lines(page, vendor_name)
    candidates = []
    for text in lines:
        address = re.split(
            r"\b(?:cell|mobile|phone|tel|e\s*-\s*mail|email|gstin|gstn)\b",
            text, maxsplit=1, flags=re.I,
        )[0]
        has_pin = bool(re.search(r"\b\d{6}\b", address))
        if (has_pin or ("," in address and re.search(
                r"\b(?:road|rd|street|st|nagar|colony|avenue|ave)\b", address, re.I))):
            place = address.rsplit(",", 1)[-1]
            place = re.sub(r"\s*[-,]?\s*\d{6}\s*$", "", place).strip(" .:-")
            if re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", place):
                candidates.append((has_pin, re.sub(r"\s+", " ", place)))
        if address != text:
            break
    return max(candidates, key=lambda candidate: candidate[0])[1] if candidates else None


def _vendor_address(page, vendor_name):
    lines, has_buyer_boundary = _seller_header_lines(page, vendor_name)
    parts = []
    closed = False
    for text in lines[1:]:
        state = re.match(r"state\s+name\s*[:.-]?\s*(.*)", text, re.I)
        if state and parts and (not closed or has_buyer_boundary):
            state_name = re.split(r"\s*,?\s*\bcode\b", state.group(1), maxsplit=1, flags=re.I)[0]
            state_name = state_name.strip(" ,:.-")
            if state_name and all(state_name.lower() not in part.lower() for part in parts):
                parts.append(state_name)
            continue
        if closed:
            continue
        address = re.split(
            r"\b(?:cell|mobile|phone|tel|e\s*-\s*mail|email|gstin|gstn|gst)\b",
            text, maxsplit=1, flags=re.I,
        )[0].strip(" ,")
        if address != text.strip(" ,"):
            closed = True
        if not address:
            continue
        if re.fullmatch(r"[\d\s,.-]{7,}", address):
            closed = True
            continue
        if not parts and not re.search(
            r"\d|\b(?:address|plot|road|street|nagar|colony|avenue)\b", address, re.I
        ):
            continue
        address = re.sub(r"\s+([,.;:])", r"\1", address)
        address = re.sub(r"([,;])(?=\S)", r"\1 ", address).strip(" ,")
        if address:
            parts.append(address)
    return ", ".join(parts) if parts else None


def _items(page):
    words = _words(page)
    skew = _page_skew(page)
    headers = [
        item for item in build_items({"pages": [page]})
        if re.search(r"\b(?:product\s+name|description\s+of\s+goods|item\s+(?:name|description)|particulars)\b",
                     item["text"], re.I)
    ]
    if not headers:
        return []
    header = min(headers, key=lambda item: item["box"]["top"])
    box = header["box"]
    header_y = box["center_y"] - skew * box["center_x"]
    column_headers = [
        word for word in words
        if abs(_aligned_y(word, skew) - header_y) <= max(12, box["height"])
        and word["left"] > box["right"]
        and re.fullmatch(r"UPC|HSN|MRP|QTY|QUANTITY|RATE|PRICE|AMOUNT", word["text"], re.I)
    ]
    if not column_headers:
        return []
    right = min(word["left"] for word in column_headers)
    header_bottom = box["bottom"] - skew * box["center_x"]
    below = [word for word in words if _aligned_y(word, skew) > header_bottom and word["left"] < right]
    stop_words = [
        word for word in below
        if re.match(r"adjustments?|total|subtotal", word["text"], re.I)
        or word["text"].lower() in ("output", "rounded")
        or (word["text"].upper() in ("CGST", "SGST", "IGST")
            and not any(
                other is not word and re.search(r"[A-Za-z0-9]", other["text"])
                and abs(_aligned_y(word, skew) - _aligned_y(other, skew)) <= 5
                for other in below
            ))
    ]
    for word in below:
        if word["text"].lower() != "round":
            continue
        for other in below:
            if (other["text"].lower() == "off"
                    and 0 <= other["left"] - word["right"] <= 20
                    and abs(_aligned_y(word, skew) - _aligned_y(other, skew)) <= 5):
                stop_words.extend((word, other))
    bottom = min((_aligned_y(word, skew) for word in stop_words), default=page["height"])
    below = [word for word in below if _aligned_y(word, skew) < bottom]

    codes = [
        word for word in below
        if re.fullmatch(r"\d{7,8}", word["text"]) and word["left"] < box["left"]
    ]
    if codes:
        anchors = sorted(codes, key=lambda word: _aligned_y(word, skew))
        left = min(word["right"] for word in codes) + 1
    else:
        anchors = sorted([
            word for word in below
            if re.fullmatch(r"\d{1,3}", word["text"])
            and word["left"] < box["left"] * 0.55
        ], key=lambda word: _aligned_y(word, skew))
        if not anchors:
            return []
        left = max(word["right"] for word in anchors) + 1
    names = []
    for index, anchor in enumerate(anchors):
        start = _aligned_y(anchor, skew)
        end = _aligned_y(anchors[index + 1], skew) - 4 if index + 1 < len(anchors) else bottom
        selected = [
            word for word in below
            if left <= word["left"] and word["right"] <= right + 1 and start - 5 <= _aligned_y(word, skew) < end
        ]
        name = " ".join(word["text"] for word in _ordered_line_words(selected, skew))
        name = re.sub(r"\s+(?:Rs\s*:?\s*)?\d[\d,]*\.\d+\s*$", "", name, flags=re.I)
        name = re.sub(r"\s+Rs\s*:\s*\d+\s*$", "", name, flags=re.I)
        name = re.sub(r"\s+([,.)%])", r"\1", name)
        name = re.sub(r"([(])\s+", r"\1", name).strip()
        if re.search(r"[A-Za-z]", name):
            names.append(name)
    return names


def _total(page):
    words = _words(page)
    skew = _page_skew(page)
    items = build_items({"pages": [page]})
    payable = [item for item in items if re.search(r"\b(?:net\s+payable|amount\s+payable|grand\s+total)\b", item["text"], re.I)]
    for label in payable:
        box = label["box"]
        inline = AMOUNT.search(label["text"])
        if inline:
            return inline.group().replace(",", "")
        candidates = [
            word for word in words
            if word["top"] > box["bottom"] and word["top"] < box["bottom"] + page["height"] * 0.12
            and word["left"] >= box["left"] - 10 and AMOUNT.fullmatch(word["text"])
        ]
        if candidates:
            return max(candidates, key=lambda word: word["top"])["text"].replace(",", "")
    totals = [word for word in words if re.fullmatch(r"total", word["text"], re.I)]
    for total in sorted(totals, key=lambda word: word["top"]):
        candidates = [
            word for word in words
            if word["left"] > total["right"]
            and abs(_aligned_y(word, skew) - _aligned_y(total, skew)) <= 10
            and AMOUNT.fullmatch(word["text"])
        ]
        if candidates:
            for heading in words:
                if (heading["text"].lower() != "amount"
                        or _aligned_y(heading, skew) >= _aligned_y(total, skew)):
                    continue
                if not any(
                    word["text"].lower() == "taxable"
                    and 0 < word["left"] - heading["right"] < page["width"] * 0.12
                    and abs(_aligned_y(word, skew) - _aligned_y(heading, skew)) <= 10
                    for word in words
                ):
                    continue
                center = (heading["left"] + heading["right"]) / 2
                matching = [
                    word for word in candidates
                    if abs((word["left"] + word["right"]) / 2 - center)
                    <= max(heading["right"] - heading["left"], page["width"] * 0.02)
                ]
                if matching:
                    return min(matching, key=lambda word: abs(
                        (word["left"] + word["right"]) / 2 - center
                    ))["text"].replace(",", "")
            if len(candidates) == 1:
                return candidates[0]["text"].replace(",", "")
            for heading in words:
                if (heading["text"].lower() != "amount"
                        or _aligned_y(heading, skew) >= _aligned_y(total, skew)):
                    continue
                center = (heading["left"] + heading["right"]) / 2
                if not any(
                    word is not total and word["text"].lower() == "total"
                    and 0 <= _aligned_y(heading, skew) - _aligned_y(word, skew) <= page["height"] * 0.05
                    and abs((word["left"] + word["right"]) / 2 - center) <= heading["right"] - heading["left"]
                    for word in words
                ):
                    continue
                matching = [
                    word for word in candidates
                    if abs((word["left"] + word["right"]) / 2 - center)
                    <= max(heading["right"] - heading["left"], page["width"] * 0.02)
                ]
                if matching:
                    return min(matching, key=lambda word: abs(
                        (word["left"] + word["right"]) / 2 - center
                    ))["text"].replace(",", "")
            return None
    return None


def extract_invoice(data):
    pages = data.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("Normalized OCR data must contain at least one page")
    page = pages[0]
    if not page.get("width") or not page.get("height"):
        raise ValueError("OCR page must contain width and height")
    items = build_items(data)
    height = page["height"]
    date = _field(items, "invoice_date", DATE, height)
    vendor_name = _vendor_name(page)
    return {
        "invoice_number": _field(items, "invoice_number", INVOICE_NUMBER, height),
        "invoice_date": _format_date(date),
        "vendor_name": vendor_name,
        "vendor_gstin": _field(items, "vendor_gstin", GSTIN, height),
        "vendor_place": _vendor_place(page, vendor_name),
        "vendor_address": _vendor_address(page, vendor_name),
        "items": [name for current_page in pages for name in _items(current_page)],
        "total_amount": next((total for current_page in reversed(pages)
                              if (total := _total(current_page)) is not None), None),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Extract invoice details from normalized Google Vision JSON. "
                    "Results are heuristic and OCR text should be reviewed. "
                    "Vendor place is taken from the address, not verified as a district. "
                    "Invoice dates are formatted as DD/MM/YYYY. "
                    "Two-digit years follow Python's 1969-2068 convention."
    )
    parser.add_argument("input", nargs="?", type=Path, default=DEFAULT_INPUT,
                        help="normalized JSON file (defaults to output\\normalized\\mani.json)")
    args = parser.parse_args()
    with args.input.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("Normalized OCR data must be a JSON object")
    result = extract_invoice(data)
    print(json.dumps(result, indent=4, ensure_ascii=True))


if __name__ == "__main__":
    main()