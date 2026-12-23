
package com.indu.vendor_ledger_backend.storage.service;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.Set;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import com.indu.vendor_ledger_backend.exception.ResourceNotFoundException;

import org.springframework.core.io.Resource;
import org.springframework.core.io.UrlResource;

import java.net.MalformedURLException;


@Service
public class LocalBillStorageService {

    private static final long MAX_FILE_SIZE = 10 * 1024 * 1024;

    private static final Set<String> ALLOWED_EXTENSIONS =
            Set.of("jpg", "jpeg", "png", "pdf");

    private static final Set<String> ALLOWED_CONTENT_TYPES =
            Set.of("image/jpeg", "image/png", "application/pdf");

    private final Path storageRoot;

    public LocalBillStorageService(
            @Value("${app.storage.location}") String storageLocation) {

        this.storageRoot = Paths.get(storageLocation)
                .toAbsolutePath()
                .normalize();
    }

    public String storeFile(MultipartFile file) {

        if (file == null || file.isEmpty()) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Please select a bill file"
            );
        }

        if (file.getSize() > MAX_FILE_SIZE) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "File size cannot exceed 10 MB"
            );
        }

        String originalFilename = file.getOriginalFilename();

        if (originalFilename == null || originalFilename.isBlank()) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Invalid filename"
            );
        }

        String safeFilename = originalFilename.replace("\\", "/");
        safeFilename = safeFilename.substring(
                safeFilename.lastIndexOf("/") + 1
        );

        int dotIndex = safeFilename.lastIndexOf(".");

        if (dotIndex <= 0 || dotIndex == safeFilename.length() - 1) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "File must have a valid extension"
            );
        }

        String extension = safeFilename.substring(dotIndex + 1)
                .toLowerCase();

        if (!ALLOWED_EXTENSIONS.contains(extension)) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Only JPG, JPEG, PNG and PDF files are allowed"
            );
        }

        String contentType = file.getContentType();

        if (contentType == null ||
                !ALLOWED_CONTENT_TYPES.contains(contentType.toLowerCase())) {

            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST,
                    "Unsupported file content type"
            );
        }

        String year = String.valueOf(
                java.time.Year.now().getValue()
        );

        String generatedFilename =
                UUID.randomUUID() + "." + extension;

        String relativeKey = year + "/" + generatedFilename;

        try {
            Path targetDirectory = storageRoot.resolve(year).normalize();

            Files.createDirectories(targetDirectory);

            Path targetFile = targetDirectory
                    .resolve(generatedFilename)
                    .normalize();

            if (!targetFile.startsWith(storageRoot)) {
                throw new ResponseStatusException(
                        HttpStatus.BAD_REQUEST,
                        "Invalid storage path"
                );
            }

            try (InputStream inputStream = file.getInputStream()) {
                Files.copy(
                        inputStream,
                        targetFile,
                        StandardCopyOption.REPLACE_EXISTING
                );
            }

            return relativeKey;

        } catch (IOException ex) {
            throw new ResponseStatusException(
                    HttpStatus.INTERNAL_SERVER_ERROR,
                    "Unable to store bill file",
                    ex
            );
        }
    }
    //to preview the uploaded file in FE
    public Resource loadFile(String storageKey) {

        try {
            Path filePath = storageRoot.resolve(storageKey)
                    .normalize();

            // Prevent access outside the bill-storage folder
            if (!filePath.startsWith(storageRoot)) {
                throw new IllegalArgumentException("Invalid file path");
            }

            if (!Files.exists(filePath) || !Files.isRegularFile(filePath)) {
                throw new ResourceNotFoundException("Bill file not found");
            }

            return new UrlResource(filePath.toUri());

        } catch (MalformedURLException ex) {
            throw new IllegalStateException("Unable to read bill file", ex);
        }
    }
}
