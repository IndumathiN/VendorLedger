import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

RAW_DIR = BASE_DIR / "output" / "raw"
NORMALIZED_DIR = BASE_DIR / "output" / "normalized"


def get_bounding_box(bounding_box):
    """
    Convert Google Vision bounding box into
    a consistent list of x,y coordinates.
    """

    if not bounding_box:
        return []

    vertices = bounding_box.get("vertices", [])

    if not vertices:
        vertices = bounding_box.get("normalized_vertices", [])

    return [
        {
            "x": vertex.get("x", 0),
            "y": vertex.get("y", 0)
        }
        for vertex in vertices
    ]


def get_word_text(word):
    """Combine symbols belonging to one word."""

    return "".join(
        symbol.get("text", "")
        for symbol in word.get("symbols", [])
    )


def normalize_google_vision(raw_json, image_path):
    annotation = raw_json.get("full_text_annotation", {})

    normalized_pages = []

    for page_index, page in enumerate(annotation.get("pages", [])):

        normalized_blocks = []

        for block_index, block in enumerate(page.get("blocks", [])):

            block_paragraphs = []
            normalized_words = []

            for paragraph_index, paragraph in enumerate(
                block.get("paragraphs", [])
            ):

                paragraph_words = []

                for word_index, word in enumerate(
    paragraph.get("words", [])
):

                    word_text = get_word_text(word)

                    word_data = {
                        "text": word_text,
                        "confidence": word.get("confidence"),
                        "bounding_box": get_bounding_box(
                            word.get("bounding_box")
                        ),
                        "page_index": page_index,
                        "block_index": block_index,
                        "paragraph_index": paragraph_index,
                        "word_index": word_index
                    }

                    normalized_words.append(word_data)
                    paragraph_words.append(word_text)

                block_paragraphs.append(" ".join(paragraph_words))

            block_text = "\n".join(block_paragraphs)

            normalized_blocks.append({
                "block_index": block_index,
                "text": block_text,
                "confidence": block.get("confidence"),
                "bounding_box": get_bounding_box(
                    block.get("bounding_box")
                ),
                "words": normalized_words
            })

        normalized_pages.append({
            "page_index": page_index,
            "width": page.get("width"),
            "height": page.get("height"),
            "blocks": normalized_blocks
        })

    result = {
        "engine": "GOOGLE_VISION",
        "input_image": image_path,
        "extracted_text": annotation.get("text", ""),
        "pages": normalized_pages
    }

    return result


def main():
    filename = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "annai.json"
    )

    raw_file = RAW_DIR / filename

    if not raw_file.exists():
        raise FileNotFoundError(
            f"Raw OCR JSON not found: {raw_file}"
        )

    with raw_file.open("r", encoding="utf-8") as file:
        raw_json = json.load(file)

    image_name = raw_file.stem + ".jpeg"

    normalized_result = normalize_google_vision(
        raw_json,
        f"invoices/{image_name}"
    )

    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)

    output_file = NORMALIZED_DIR / filename

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(
            normalized_result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Normalization completed successfully.")
    print(f"Normalized JSON saved: {output_file}")


if __name__ == "__main__":
    main()