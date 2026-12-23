
from .ocr_loader import get_typical_text_height


def group_tokens_into_lines(tokens, tolerance=None):
    """
    Groups OCR tokens that appear on approximately the same
    horizontal line. Each line is then sorted from left to right.
    """
    if not tokens:
        return []

    typical_height = get_typical_text_height(tokens)

    if tolerance is None:
        tolerance = typical_height * 0.65

    sorted_tokens = sorted(tokens, key=lambda token: token.center_y)

    lines = []

    for token in sorted_tokens:
        matching_line = None

        for line in lines:
            average_y = sum(
                item.center_y for item in line
            ) / len(line)

            if abs(token.center_y - average_y) <= tolerance:
                matching_line = line
                break

        if matching_line is None:
            lines.append([token])
        else:
            matching_line.append(token)

    # Sort each line from left to right.
    for line in lines:
        line.sort(key=lambda token: token.x1)

    # Sort lines from top to bottom.
    lines.sort(
        key=lambda line: min(token.center_y for token in line)
    )

    return lines


def build_layout(lines):
    """
    Creates a readable representation of the invoice layout.
    Coordinates and confidence are retained for later extraction.
    """
    layout = []

    for line_number, line in enumerate(lines, start=1):
        line_text = " | ".join(token.text for token in line)

        layout.append({
            "line_number": line_number,
            "text": line_text,
            "tokens": [
                {
                    "text": token.text,
                    "confidence": round(token.confidence, 3),
                    "x1": round(token.x1, 1),
                    "y1": round(token.y1, 1),
                    "x2": round(token.x2, 1),
                    "y2": round(token.y2, 1),
                    "center_x": round(token.center_x, 1),
                    "center_y": round(token.center_y, 1)
                }
                for token in line
            ]
        })

    return layout


def print_layout(layout):
    for line in layout:
        print(
            f"Line {line['line_number']:02d} "
            f"(y={line['tokens'][0]['center_y']}): "
            f"{line['text']}"
        )
