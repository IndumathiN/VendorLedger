
import json
import sys
from pathlib import Path

from extractors.ocr_loader import load_ocr_json
from extractors.layout_analyzer import (
    group_tokens_into_lines,
    build_layout
)
from extractors.header_extractor import extract_header
from extractors.item_extractor import extract_items

# Project folder
BASE_DIR = Path(__file__).resolve().parent

# Default OCR JSON file
DEFAULT_JSON = BASE_DIR / "results" / "mani_res.json"


def main():

    # Allow a JSON file path to be supplied when running the program.
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])

        if not input_path.is_absolute():
            input_path = BASE_DIR / input_path
    else:
        input_path = DEFAULT_JSON

    if not input_path.exists():
        print(f"ERROR: OCR JSON file not found: {input_path}")
        print("Please check the JSON file name and path.")
        return

    print("=" * 60)
    print("VENDOR LEDGER - INVOICE HEADER EXTRACTION")
    print("=" * 60)

    print(f"\nInput JSON: {input_path.name}")

    # Step 1: Load OCR tokens, coordinates and confidence scores.
    tokens = load_ocr_json(input_path)

    print(f"Total OCR tokens loaded: {len(tokens)}")

    # Step 2: Group tokens into visual text lines.
    lines = group_tokens_into_lines(tokens)

    print(f"Total text lines identified: {len(lines)}")

    # Step 3: Build layout information.
    layout = build_layout(lines)

    # Step 4: Extract invoice header fields.
    header = extract_header(layout)
    items = extract_items(layout)
    # Step 5: Display extracted results.
    print("\nHEADER EXTRACTION RESULT")
    print("-" * 60)

    print(json.dumps(header, indent=4, ensure_ascii=False))

    # Step 6: Save extracted result as a separate JSON file.
    output_path = (
        BASE_DIR
        / "results"
        / f"{input_path.stem}_header_extraction.json"
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
    {
        "header_extraction": header,
        "item_extraction": items
    },
    file,
    indent=4,
    ensure_ascii=False
)

    print("\n" + "=" * 60)
    print("EXTRACTION COMPLETED")
    print(f"Output saved to: {output_path}")
    print("=" * 60)


if __name__ == "__main__":
    main()
