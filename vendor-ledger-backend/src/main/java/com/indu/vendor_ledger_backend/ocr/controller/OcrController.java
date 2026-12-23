package com.indu.vendor_ledger_backend.ocr.controller;

import com.indu.vendor_ledger_backend.ocr.service.ImagePreprocessingService;
import com.indu.vendor_ledger_backend.ocr.service.OcrService;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;

import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import java.nio.file.Path;


import java.util.Locale;

import com.indu.vendor_ledger_backend.ocr.service.BillDataExtractionService;
import com.indu.vendor_ledger_backend.ocr.dto.BillExtractionResponse;

import java.nio.file.StandardCopyOption;

import java.util.Map;
import java.util.LinkedHashMap;

import com.indu.vendor_ledger_backend.ocr.service.InvoiceRegionService;

@RestController
@RequestMapping("/api/ocr")
@CrossOrigin(origins = "http://localhost:4200")
public class OcrController {

    private final OcrService ocrService;
    private final ImagePreprocessingService preprocessingService;
    
    @Autowired
    private BillDataExtractionService billDataExtractionService;
    
    @Autowired
    private InvoiceRegionService invoiceRegionService;
    
    public OcrController(OcrService ocrService,
    		ImagePreprocessingService preprocessingService) {
        this.ocrService = ocrService;
        this.preprocessingService=preprocessingService;
    }

    @PostMapping("/testWithoutImgProcess")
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
    
    @PostMapping("/test")
    public ResponseEntity<String> testOcrWithImgProcessing(
            @RequestParam("file") MultipartFile file) throws IOException {

        if (file.isEmpty()) {
            return ResponseEntity.badRequest()
                    .body("Please upload a bill image.");
        }

        Path tempPath = Files.createTempFile(
                "bill-ocr-", ".png"
        );

        File processedFile = null;

        try {
            // Save uploaded image
            Files.copy(
                    file.getInputStream(),
                    tempPath,
                    StandardCopyOption.REPLACE_EXISTING
            );

            // Preprocess the image
            processedFile = preprocessingService.preprocess(
                    tempPath.toFile()
            );

            // Extract text using Tesseract
            String extractedText =
                    ocrService.extractText(processedFile);

            return ResponseEntity.ok(extractedText);

        } finally {

            // Delete original temporary file
            Files.deleteIfExists(tempPath);

            // Delete processed temporary file
            if (processedFile != null) {
                Files.deleteIfExists(processedFile.toPath());
            }
        }
    }
    
    @PostMapping("/extract-test")
    public ResponseEntity<BillExtractionResponse> extractTest(
            @RequestParam("file") MultipartFile file) throws Exception {

        Path tempPath = Files.createTempFile(
            "bill-ocr-", ".png"
        );

        File processedFile = null;

        try {
            Files.copy(
                file.getInputStream(),
                tempPath,
                StandardCopyOption.REPLACE_EXISTING
            );

            processedFile =
                preprocessingService.preprocess(tempPath.toFile());

            String extractedText =
                ocrService.extractText(processedFile);

            BillExtractionResponse response =
                billDataExtractionService.extractBillData(extractedText);

            return ResponseEntity.ok(response);

        } finally {
            Files.deleteIfExists(tempPath);

            if (processedFile != null) {
                Files.deleteIfExists(processedFile.toPath());
            }
        }
    }
    

	@PostMapping("/region-test")
	public ResponseEntity<Map<String, String>> regionTest(
	        @RequestParam("file") MultipartFile file)
	        throws Exception {
		System.out.println("Region Testing !!! ");
	    Path tempPath = Files.createTempFile(
	        "bill-ocr-",
	        ".upload"
	    );
	
	    File processedFile = null;
	
	    Map<String, File> regions = new LinkedHashMap<>();
	
	    Map<String, String> results = new LinkedHashMap<>();
	
	    try {
	        Files.copy(
	            file.getInputStream(),
	            tempPath,
	            StandardCopyOption.REPLACE_EXISTING
	        );
	
	        processedFile =
	            preprocessingService.preprocess(tempPath.toFile());
	
	        regions = invoiceRegionService.cropRegions(
	            processedFile
	        );
	
	        for (Map.Entry<String, File> entry :
	                regions.entrySet()) {
	
	            String regionName = entry.getKey();
	            File regionFile = entry.getValue();
	
	            String extractedText =
	                ocrService.extractText(regionFile);
	
	            results.put(regionName, extractedText);
	        }
	
	        return ResponseEntity.ok(results);
	
	    } finally {
	
	        Files.deleteIfExists(tempPath);
	
	        if (processedFile != null) {
	            Files.deleteIfExists(processedFile.toPath());
	        }
	
	        for (File regionFile : regions.values()) {
	            Files.deleteIfExists(regionFile.toPath());
	        }
	    }
	}
	
	@PostMapping("/region-extract-test")
	public ResponseEntity<BillExtractionResponse> extractBillFromRegions(
	        @RequestParam("file") MultipartFile file) throws IOException {

	    Path uploadedPath = Files.createTempFile("bill-upload-", ".upload");
	    File processedFile = null;
	    Map<String, File> regions = new LinkedHashMap<>();

	    try {
	        // Step 1: Save uploaded image temporarily
	        Files.copy(
	                file.getInputStream(),
	                uploadedPath,
	                StandardCopyOption.REPLACE_EXISTING
	        );

	        // Step 2: Preprocess image
	        processedFile = preprocessingService.preprocess(
	                uploadedPath.toFile()
	        );

	        // Step 3: Divide invoice into regions
	        regions = invoiceRegionService.cropRegions(processedFile);

	        // Step 4: Run OCR separately on each region
	        Map<String, String> regionTexts = new LinkedHashMap<>();

	        for (Map.Entry<String, File> entry : regions.entrySet()) {
	            String extractedText = ocrService.extractText(entry.getValue());
	            regionTexts.put(entry.getKey(), extractedText);
	        }

	        // Step 5: Extract structured bill information
	        BillExtractionResponse response =
	                billDataExtractionService.extractBillData(
	                        regionTexts.get("header"),
	                        regionTexts.get("items"),
	                        regionTexts.get("totals")
	                );

	        return ResponseEntity.ok(response);

	    } finally {
	        // Step 6: Clean up temporary files
	        Files.deleteIfExists(uploadedPath);

	        if (processedFile != null) {
	            Files.deleteIfExists(processedFile.toPath());
	        }

	        for (File regionFile : regions.values()) {
	            Files.deleteIfExists(regionFile.toPath());
	        }
	    }
	}

}