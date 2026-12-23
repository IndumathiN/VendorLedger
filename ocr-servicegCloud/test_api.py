import io
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from google.api_core.exceptions import ServiceUnavailable
from google.auth.exceptions import DefaultCredentialsError
from PIL import Image

import api
from google_vision_ocr import VisionOCRError


def image_bytes():
    output = io.BytesIO()
    Image.new("RGB", (2, 2), "white").save(output, format="PNG")
    return output.getvalue()


def ocr_block(text, x, y):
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


class InvoiceApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app, raise_server_exceptions=False)
        self.image = image_bytes()

    def post_image(self, content=None):
        if content is None:
            content = self.image
        return self.client.post(
            "/api/extract-invoice",
            files={"file": ("invoice.png", content, "image/png")},
        )

    def test_upload_runs_the_existing_extraction_pipeline(self):
        raw = {"full_text_annotation": {"pages": [{
            "width": 600, "height": 600, "blocks": [
                ocr_block("ACME TRADERS", 10, 10),
                ocr_block("10 Main Road , Chennai", 10, 30),
                ocr_block("Buyer ( Bill to )", 10, 50),
                ocr_block("Bill Date : 1-7-2026", 300, 70),
            ],
        }]}}
        with patch("main.detect_image_with_google_vision", return_value=raw) as detect:
            response = self.post_image()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["vendor_name"], "ACME TRADERS")
        self.assertEqual(response.json()["vendor_address"], "10 Main Road, Chennai")
        self.assertEqual(response.json()["invoice_date"], "01/07/2026")
        self.assertIn("total_amount", response.json())
        detect.assert_called_once_with(self.image)

    def test_missing_empty_and_invalid_files(self):
        with patch("api.process_invoice_bytes") as process:
            self.assertEqual(self.client.post("/api/extract-invoice").status_code, 422)
            self.assertEqual(self.post_image(b"").status_code, 400)
            self.assertEqual(self.post_image(b"not an image").status_code, 415)
            self.assertEqual(self.post_image(self.image[:25]).status_code, 415)
            process.assert_not_called()

    def test_size_and_pixel_limits(self):
        with patch("api.process_invoice_bytes") as process:
            with patch("api.MAX_IMAGE_BYTES", 10):
                self.assertEqual(self.post_image().status_code, 413)
            with patch("api.MAX_IMAGE_PIXELS", 3):
                self.assertEqual(self.post_image().status_code, 413)
            process.assert_not_called()

    def test_ocr_and_unexpected_errors_do_not_expose_details(self):
        cases = [
            (VisionOCRError("sensitive details"), 502),
            (ServiceUnavailable("sensitive details"), 502),
            (DefaultCredentialsError("sensitive details"), 503),
            (RuntimeError("sensitive details"), 500),
        ]
        for error, status in cases:
            with self.subTest(status=status, error=type(error).__name__):
                with patch("api.process_invoice_bytes", side_effect=error):
                    with self.assertLogs("api", level="ERROR"):
                        response = self.post_image()
                self.assertEqual(response.status_code, status)
                self.assertNotIn("sensitive details", response.text)

    def test_no_readable_ocr_text_is_reported_as_ocr_failure(self):
        with patch("main.detect_image_with_google_vision", return_value={"full_text_annotation": {}}):
            with self.assertLogs("api", level="ERROR"):
                response = self.post_image()
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["detail"], "OCR processing failed")


if __name__ == "__main__":
    unittest.main()
