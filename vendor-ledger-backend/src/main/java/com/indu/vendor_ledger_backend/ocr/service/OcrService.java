package com.indu.vendor_ledger_backend.ocr.service;

import net.sourceforge.tess4j.Tesseract;
import net.sourceforge.tess4j.TesseractException;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.File;

@Service
public class OcrService {

    @Value("${app.ocr.data-path}")
    private String dataPath;

    @Value("${app.ocr.language:eng}")
    private String language;

    private Tesseract createTesseract() {

        Tesseract tesseract = new Tesseract();

        tesseract.setDatapath(dataPath);
        tesseract.setLanguage(language);
        
     // Treat the invoice as a page with multiple text regions
        tesseract.setPageSegMode(3);

        // Preserve spaces between columns where possible
        tesseract.setVariable(
            "preserve_interword_spaces", "1"
        );
        tesseract.setVariable("user_defined_dpi", "300");

        return tesseract;
    }

    public String extractText(File file) {

        try {
            Tesseract tesseract = createTesseract();

            return tesseract.doOCR(file);

        } catch (TesseractException ex) {

            throw new RuntimeException(
                    "Unable to extract text from bill: " + ex.getMessage(),
                    ex
            );
        }
    }
}