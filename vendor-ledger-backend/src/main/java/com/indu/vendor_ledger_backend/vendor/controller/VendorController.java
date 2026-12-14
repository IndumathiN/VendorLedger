package com.indu.vendor_ledger_backend.vendor.controller;

import com.indu.vendor_ledger_backend.vendor.dto.VendorRequest;
import com.indu.vendor_ledger_backend.vendor.dto.VendorResponse;
import com.indu.vendor_ledger_backend.vendor.service.VendorService;

import jakarta.validation.Valid;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/vendors")
@CrossOrigin(origins = "http://localhost:4200")
public class VendorController {

    private final VendorService vendorService;

    public VendorController(VendorService vendorService) {
        this.vendorService = vendorService;
    }

    // 1. Create a vendor
    @PostMapping
    public ResponseEntity<VendorResponse> createVendor(
            @Valid @RequestBody VendorRequest request) {

        VendorResponse response = vendorService.createVendor(request);

        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(response);
    }

    // 2. Get all vendors
    @GetMapping
    public ResponseEntity<List<VendorResponse>> getAllVendors() {

        List<VendorResponse> vendors = vendorService.getAllVendors();

        return ResponseEntity.ok(vendors);
    }

    // 3. Get vendor by ID
    @GetMapping("/{id}")
    public ResponseEntity<VendorResponse> getVendorById(
            @PathVariable Long id) {

        VendorResponse response = vendorService.getVendorById(id);

        return ResponseEntity.ok(response);
    }

    // 4. Update vendor
    @PutMapping("/{id}")
    public ResponseEntity<VendorResponse> updateVendor(
            @PathVariable Long id,
            @Valid @RequestBody VendorRequest request) {

        VendorResponse response = vendorService.updateVendor(id, request);

        return ResponseEntity.ok(response);
    }
}

