package com.indu.vendor_ledger_backend.ocr.controller;

import com.indu.vendor_ledger_backend.ocr.service.OcrService;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;

import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import java.nio.file.Path;
import java.nio.file.Files;

import java.util.Locale;

@RestController
@RequestMapping("/api/ocr")
@CrossOrigin(origins = "http://localhost:4200")
public class OcrController {

    private final OcrService ocrService;

    public OcrController(OcrService ocrService) {
        this.ocrService = ocrService;
    }

    @PostMapping("/test")
    public ResponseEntity<String> testOcr(
            @RequestParam("file") MultipartFile file) throws IOException {

        if (file.isEmpty()) {
            return ResponseEntity.badRequest()
                    .body("Please upload a bill image.");
        }

        Path tempPath = Files.createTempFile("bill-ocr-", ".png");

        try {
            // Read the uploaded image
            BufferedImage image = ImageIO.read(file.getInputStream());

            if (image == null) {
                return ResponseEntity.badRequest()
                        .body("Unsupported image. Please upload JPG or PNG.");
            }

            // Convert the image into a standard PNG format
            ImageIO.write(image, "png", tempPath.toFile());

            // Extract text using Tesseract
            String extractedText =
                    ocrService.extractText(tempPath.toFile());

            if (extractedText == null || extractedText.isBlank()) {
                return ResponseEntity.ok("No readable text found in the image.");
            }

            return ResponseEntity.ok(extractedText);

        } finally {
            Files.deleteIfExists(tempPath);
        }
    }
}