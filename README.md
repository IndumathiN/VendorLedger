Tesseract is the OCR engine. Tess4J will allow our Spring Boot application to communicate with it and extract text from the uploaded bill images.

Install Tesseract in windows:
1) go this link https://github.com/UB-Mannheim/tesseract/wiki?utm_source=chatgpt.com
2) download the app and install in this path C:\Program Files\Tesseract-OCR\tesseract.exe 

Steps:
1. Upload bill
JPG, PNG or PDF
2. OCR processing
Tesseract extracts the text
3. Data extraction
Identify invoice fields and line items
4. Review and correction
User verifies extracted information
5. Save to ledger
Persist verified bill data in PostgreSQL
