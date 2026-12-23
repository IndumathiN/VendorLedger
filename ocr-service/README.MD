# Vendor Ledger OCR Service

This project is a local Python toolkit for turning invoice images into OCR text and then extracting useful invoice information from the OCR output. It uses PaddleOCR for image recognition and coordinate-based heuristics to interpret the resulting text.

It is currently a set of command-line scripts; it does not expose an HTTP API or run as a server.

## Processing flow

1. `test_ocr.py` runs PaddleOCR against `invoices/mani.jpg`.
2. PaddleOCR writes its JSON result and an OCR-annotated image to `results/`.
3. `main.py` reads a PaddleOCR JSON file, uses its text, confidence scores, and bounding boxes to reconstruct lines and invoice layout, and extracts:
   - Vendor name candidate
   - Bill or invoice number and date
   - GST number and vendor place
   - Item descriptions from the invoice table
4. The extraction output includes source text, source coordinates, confidence scores, and review flags where available, so results can be checked against the invoice.

Extraction is heuristic and invoice-layout dependent. Review the output before relying on it; some fields may be missing or marked for review.

## Project files

- `test_ocr.py` — runs PaddleOCR on the configured invoice image and saves OCR artifacts.
- `main.py` — extracts header fields and item descriptions from PaddleOCR JSON.
- `extractors/ocr_loader.py` — loads OCR tokens, confidence scores, and box coordinates.
- `extractors/layout_analyzer.py` — groups tokens into lines and builds a coordinate-aware layout.
- `extractors/header_extractor.py` — extracts invoice header fields.
- `extractors/item_extractor.py` — identifies item descriptions using the invoice table layout.
- `extract_invoice.py` — separate text-based extraction script for invoice fields, totals, and item details.
- `invoices/` — input invoice images.
- `results/` — generated OCR and extraction files.
- `dummyRes/` — sample OCR JSON files.

## Setup

Use a Python environment with PaddleOCR and its compatible PaddlePaddle runtime installed to run OCR on images. This repository does not currently include a dependency manifest or pinned package versions.

For example, create and activate a virtual environment on Windows:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the PaddleOCR/PaddlePaddle packages appropriate for your operating system and hardware using PaddleOCR's installation guidance.

## Run

From this directory, run OCR on the image configured in `test_ocr.py`:

```powershell
python test_ocr.py
```

The configured input is `invoices/mani.jpg`; edit `INPUT_FILE` in `test_ocr.py` to use a different image.

Extract fields from the default OCR JSON (`results/mani_res.json`):

```powershell
python main.py
```

Or provide another OCR JSON path. Relative paths are resolved from this project directory:

```powershell
python main.py results/annai_res.json
```

`main.py` writes `<input-stem>_header_extraction.json` to `results/`. Its JSON contains `header_extraction` and `item_extraction` sections. Item extraction currently focuses on descriptions; it does not produce all item-table amounts or quantities.

The separate `extract_invoice.py` script uses a fixed input (`results/swarnasree_res.json`) and output (`results/structured_invoice.json`):

```powershell
python extract_invoice.py
```

That script uses a different, text-based set of heuristics and attempts to extract item quantities, prices, HSN codes, and invoice totals. Its input and output paths are constants in the script.

## Notes

- `test_ocr.py` is an OCR runner, not a unit-test suite.
- OCR and extraction artifacts are written under `results/`; the project `.gitignore` excludes generated results and local invoice inputs.
