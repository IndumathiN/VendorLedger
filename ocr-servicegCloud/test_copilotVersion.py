import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from copilotVersion import _format_date, _total, extract_invoice
from google_vision_ocr import extract_with_google_vision
from main import main, process_invoice


FIXTURES = Path(__file__).resolve().parent / "output" / "normalized"


class InvoiceExtractionTests(unittest.TestCase):
    def load_invoice(self, name):
        with (FIXTURES / name).open(encoding="utf-8") as file:
            return extract_invoice(json.load(file))

    def test_invoice_with_adjustments(self):
        result = self.load_invoice("mani.json")
        self.assertEqual(result["invoice_number"], "CUM27835")
        self.assertEqual(result["invoice_date"], "01/07/2026")
        self.assertEqual(result["vendor_name"], "MANI MARKETING")
        self.assertEqual(result["vendor_gstin"], "33AEJPV647231ZX")
        self.assertEqual(result["total_amount"], "2633.0")
        self.assertEqual(len(result["items"]), 10)
        self.assertEqual(result["items"][4], "PONDS OF POWDER 40G")
        self.assertTrue(all("Rebate" not in name for name in result["items"]))

    def test_invoice_with_separate_total_and_tax_summary(self):
        result = self.load_invoice("invoice-01.json")
        self.assertEqual(result["invoice_number"], "A07915")
        self.assertEqual(result["invoice_date"], "01/07/2026")
        self.assertEqual(result["vendor_name"], "MOOLCHAND & CO")
        self.assertEqual(result["vendor_gstin"], "33AAJFM2450R1ZX")
        self.assertEqual(result["vendor_place"], "Cuddalore")
        self.assertEqual(result["items"], ["Rose Water 100ml", "Rose Water 50ml"])
        self.assertEqual(result["total_amount"], "542.000")

    def test_skewed_invoice_with_particulars_header(self):
        result = self.load_invoice("swarnasree.json")
        self.assertEqual(result["invoice_date"], "03/07/2026")
        self.assertEqual(result["items"], ["power beauty soap (lime) 125gms"])
        self.assertEqual(result["total_amount"], "487.00")
        self.assertEqual(
            result["vendor_address"],
            "NO 133, SARAVANA NAGAR THIRUPAPULIYUR, CUDDALORE 607004",
        )

    def test_annai_items_and_date(self):
        result = self.load_invoice("annai.json")
        self.assertEqual(result["invoice_date"], "01/07/2026")
        self.assertEqual(result["vendor_place"], "Cuddalore")
        self.assertEqual(result["vendor_address"], "19, Siva Nagar, Vandipalayam Road, Cuddalore, Tamil Nadu")
        self.assertEqual(result["total_amount"], "5805.00")
        self.assertEqual(result["items"], [
            "NAGA RAVA 500GR (M.R.P.50)",
            "CIN ORG 40GR (M.R.P.10)",
            "Cin Confident (M.R.P.10)",
            "CIN ORG 100GR (M.R.P.42) 160PC",
            "GOKUL 70GR (M.R.P.73) 30PC NEW",
            "Gokul 140gr (M.R.P.125) 20pc NEW",
            "EXO STEEL (M.R.P.20) 360PC",
        ])

    def test_date_formats_and_invalid_date(self):
        self.assertEqual(_format_date("9-2-2024"), "09/02/2024")
        self.assertEqual(_format_date("29-Feb-24"), "29/02/2024")
        with self.assertWarnsRegex(UserWarning, "Invalid invoice date"):
            self.assertIsNone(_format_date("29-Feb-23"))

    def test_ambiguous_total_row_does_not_return_tax_amount(self):
        blocks = []
        for index, (text, x) in enumerate([("Total", 20), ("120.00", 150), ("10.00", 250)]):
            points = [
                {"x": x, "y": 400}, {"x": x + 40, "y": 400},
                {"x": x + 40, "y": 410}, {"x": x, "y": 410},
            ]
            word = {
                "text": text, "bounding_box": points, "page_index": 0,
                "block_index": index, "paragraph_index": 0, "word_index": 0,
            }
            blocks.append({"text": text, "block_index": index, "words": [word]})
        self.assertIsNone(_total({"width": 600, "height": 600, "blocks": blocks}))

    def test_vendor_place_does_not_use_buyer_address(self):
        def invoice(lines):
            blocks = []
            for index, text in enumerate(lines):
                words = []
                x, y = 10, 10 + index * 20
                for position, token in enumerate(text.split()):
                    right = x + len(token) * 7
                    words.append({
                        "text": token,
                        "bounding_box": [
                            {"x": x, "y": y}, {"x": right, "y": y},
                            {"x": right, "y": y + 8}, {"x": x, "y": y + 8},
                        ],
                        "page_index": 0, "block_index": index,
                        "paragraph_index": 0, "word_index": position,
                    })
                    x = right + 4
                blocks.append({"block_index": index, "text": text, "words": words})
            return {"pages": [{"width": 600, "height": 600, "blocks": blocks}]}

        buyer = ["Buyer ( Bill to )", "20 Market Road , Madurai"]
        self.assertEqual(
            extract_invoice(invoice(["ACME TRADERS", "5 Main Road , Chennai"] + buyer))["vendor_place"],
            "Chennai",
        )
        self.assertEqual(
            extract_invoice(invoice(["ACME TRADERS", "5 Main Road , Chennai"] + buyer))["vendor_address"],
            "5 Main Road, Chennai",
        )
        self.assertIsNone(extract_invoice(invoice(["ACME TRADERS"] + buyer))["vendor_place"])
        self.assertIsNone(extract_invoice(invoice(["ACME TRADERS"] + buyer))["vendor_address"])

    def test_missing_fields_are_not_invented(self):
        result = extract_invoice({"pages": [{"width": 100, "height": 100, "blocks": []}]})
        self.assertEqual(result, {
            "invoice_number": None,
            "invoice_date": None,
            "vendor_name": None,
            "vendor_gstin": None,
            "vendor_place": None,
            "vendor_address": None,
            "items": [],
            "total_amount": None,
        })

    def test_missing_pages_are_rejected(self):
        with self.assertRaises(ValueError):
            extract_invoice({"pages": []})


class InvoicePipelineTests(unittest.TestCase):
    def test_image_to_invoice_with_mocked_vision(self):
        def block(text, x, y):
            words = []
            for token in text.split():
                right = x + len(token) * 7
                words.append({
                    "symbols": [{"text": character} for character in token],
                    "bounding_box": {"vertices": [
                        {"x": x, "y": y}, {"x": right, "y": y},
                        {"x": right, "y": y + 8}, {"x": x, "y": y + 8},
                    ]},
                })
                x = right + 4
            return {"paragraphs": [{"words": words}]}

        raw = {"full_text_annotation": {"pages": [{
            "width": 600, "height": 600, "blocks": [
                block("ACME TRADERS", 10, 10),
                block("10 Main Road , Chennai", 10, 30),
                block("Buyer ( Bill to )", 10, 50),
                block("Bill Date : 1-7-2026", 300, 70),
            ],
        }]}}
        response = SimpleNamespace(error=SimpleNamespace(message=""), _pb=object())
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "invoice.jpg"
            image.write_bytes(b"synthetic image")
            with patch("google_vision_ocr.vision.ImageAnnotatorClient") as client, \
                    patch("google_vision_ocr.MessageToDict", return_value=raw):
                client.return_value.document_text_detection.return_value = response
                result = process_invoice(image)
            self.assertEqual(result["vendor_name"], "ACME TRADERS")
            self.assertEqual(result["vendor_address"], "10 Main Road, Chennai")
            self.assertEqual(result["invoice_date"], "01/07/2026")
            self.assertEqual(list(Path(directory).iterdir()), [image])
            client.return_value.document_text_detection.assert_called_once()

    def test_vision_error_is_reported(self):
        response = SimpleNamespace(error=SimpleNamespace(message="Vision request failed"))
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "invoice.jpg"
            image.write_bytes(b"synthetic image")
            with patch("google_vision_ocr.vision.ImageAnnotatorClient") as client:
                client.return_value.document_text_detection.return_value = response
                with self.assertRaisesRegex(RuntimeError, "Vision request failed"):
                    process_invoice(image)

    def test_missing_image_is_rejected_before_vision(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("google_vision_ocr.vision.ImageAnnotatorClient") as client:
                with self.assertRaises(FileNotFoundError):
                    process_invoice(Path(directory) / "missing.jpg")
                client.assert_not_called()

    def test_command_prints_only_result_json(self):
        expected = {"invoice_number": "123", "total_amount": "50.00"}
        output = io.StringIO()
        with patch.object(sys, "argv", ["main.py", "invoice.jpg"]), \
                patch("main.process_invoice", return_value=expected) as process, \
                contextlib.redirect_stdout(output):
            main()
        process.assert_called_once_with(Path("invoice.jpg"))
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_raw_ocr_command_still_saves_response(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "invoice.jpg"
            output = Path(directory) / "raw"
            with patch("google_vision_ocr.detect_with_google_vision", return_value={"text": "test"}), \
                    patch("google_vision_ocr.OUTPUT_DIR", output), \
                    contextlib.redirect_stdout(io.StringIO()):
                path = extract_with_google_vision(image)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"text": "test"})


if __name__ == "__main__":
    unittest.main()
