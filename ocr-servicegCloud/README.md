# Google Vision invoice extraction

Install the dependencies and configure Google Cloud Application Default
Credentials for a project with the Vision API enabled:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
gcloud auth application-default login
```

Extract invoice fields from an image:

```powershell
python .\main.py .\invoices\bill.jpg
```

The command sends the image to Google Cloud Vision and prints the extracted
fields as JSON. It does not save raw or normalized OCR output. Extraction is
heuristic: review the result, including OCR text and missing or ambiguous
values. Vendor place is an address-derived location, not a verified district.

The existing scripts can still save raw and normalized OCR results separately.
Treat invoice images and OCR output as sensitive data.

## REST API

Start the API from this directory:

```powershell
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```

Send an image as the multipart `file` field:

```powershell
curl.exe -X POST -F "file=@C:\path\to\bill.jpg" http://127.0.0.1:8000/api/extract-invoice
```

The response is the same JSON object as the command-line extractor. The API
accepts JPEG, PNG, WebP, GIF, BMP, and TIFF images up to 10 MiB and 20 million
pixels. Missing files return 422, empty files 400, invalid or unsupported
images 415, and oversized images 413. OCR failures return 502, unavailable
Google credentials return 503, and unexpected errors return 500.

Google credentials remain on the backend, configured through Application
Default Credentials; do not send them from the client. The uploaded image is
sent to Google Cloud Vision. Multipart uploads may be temporarily spooled by
the server and are closed after processing. Configure an upstream request-size
limit, authentication, and TLS before exposing the API beyond localhost.

Run the local tests with `python -m unittest -v`. The invoice regression tests
require the existing JSON samples in `output\normalized`; the pipeline test
mocks Vision and does not send an image to Google.
