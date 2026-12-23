
from paddleocr import PaddleOCR
from pathlib import Path
import time

# Project folders
BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "invoices" / "mani.jpg"
OUTPUT_DIR = BASE_DIR / "results"

OUTPUT_DIR.mkdir(exist_ok=True)

# Initialize PaddleOCR
print("Initializing PaddleOCR...")
start_init = time.perf_counter()
ocr = PaddleOCR(
    lang="en",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False
)
end_init = time.perf_counter()
print(f"PaddleOCR initialized in {end_init - start_init:.2f} seconds.") 

# Run OCR
print("Processing invoice...")
start_ocr = time.perf_counter()
results = ocr.predict(str(INPUT_FILE))
end_ocr = time.perf_counter()

print(f"OCR processing time: {end_ocr - start_ocr:.2f} seconds")

# Save results
start_save = time.perf_counter()
# Save OCR results
for result in results:
    result.print()
    result.save_to_json(str(OUTPUT_DIR))
    result.save_to_img(str(OUTPUT_DIR))

end_save = time.perf_counter()

print(f"Saving time: {end_save - start_save:.2f} seconds")
print("\nOCR completed successfully!")
print(f"Check your results folder: {OUTPUT_DIR}")
