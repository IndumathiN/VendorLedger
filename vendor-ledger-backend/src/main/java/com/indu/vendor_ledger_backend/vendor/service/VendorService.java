package com.indu.vendor_ledger_backend.vendor.service;


import java.util.List;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.indu.vendor_ledger_backend.exception.DuplicateVendorException;
import com.indu.vendor_ledger_backend.exception.ResourceNotFoundException;
import com.indu.vendor_ledger_backend.vendor.dto.VendorRequest;
import com.indu.vendor_ledger_backend.vendor.dto.VendorResponse;
import com.indu.vendor_ledger_backend.vendor.entity.Vendor;
import com.indu.vendor_ledger_backend.vendor.repository.VendorRepository;

@Service
@Transactional
public class VendorService {

    private final VendorRepository vendorRepository;

    public VendorService(VendorRepository vendorRepository) {
        this.vendorRepository = vendorRepository;
    }

    // Register vendor
    public VendorResponse createVendor(VendorRequest request) {

        String gstNumber = normalizeGst(request.getGstNumber());

        if (gstNumber != null &&
                vendorRepository.existsByGstNumber(gstNumber)) {
            throw new DuplicateVendorException(
                    "Vendor with this GST number already exists");
        }

        Vendor vendor = new Vendor();

        vendor.setVendorName(request.getVendorName().trim());
        vendor.setGstNumber(gstNumber);
        vendor.setPhone(normalizeOptional(request.getPhone()));
        vendor.setAddress(normalizeOptional(request.getAddress()));
        vendor.setPlace(normalizeOptional(request.getPlace()));

        Vendor savedVendor = vendorRepository.save(vendor);

        return mapToResponse(savedVendor);
    }

    // Get all vendors
    @Transactional(readOnly = true)
    public List<VendorResponse> getAllVendors() {

        return vendorRepository.findAll()
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    // Get vendor by ID
    @Transactional(readOnly = true)
    public VendorResponse getVendorById(Long vendorId) {

        Vendor vendor = vendorRepository.findById(vendorId)
                .orElseThrow(() ->
                    new ResourceNotFoundException(
                        "Vendor not found with ID: " + vendorId));

        return mapToResponse(vendor);
    }

    // Update vendor
    public VendorResponse updateVendor(
            Long vendorId, VendorRequest request) {

        Vendor vendor = vendorRepository.findById(vendorId)
                .orElseThrow(() ->
                    new ResourceNotFoundException(
                        "Vendor not found with ID: " + vendorId));

        String gstNumber = normalizeGst(request.getGstNumber());

        if (gstNumber != null &&
                vendorRepository.existsByGstNumberAndVendorIdNot(
                        gstNumber, vendorId)) {
            throw new IllegalArgumentException(
                    "GST number already belongs to another vendor");
        }

        vendor.setVendorName(request.getVendorName().trim());
        vendor.setGstNumber(gstNumber);
        vendor.setPhone(normalizeOptional(request.getPhone()));
        vendor.setAddress(normalizeOptional(request.getAddress()));
        vendor.setPlace(normalizeOptional(request.getPlace()));

        Vendor updatedVendor = vendorRepository.save(vendor);

        return mapToResponse(updatedVendor);
    }
    
    public VendorResponse updateVendorStatus(
            Long vendorId,
            Boolean active) {

        Vendor vendor = vendorRepository.findById(vendorId)
            .orElseThrow(() ->
                new ResourceNotFoundException(
                    "Vendor not found with ID: " + vendorId
                )
            );

        vendor.setActive(active);

        Vendor updatedVendor = vendorRepository.save(vendor);

        return mapToResponse(updatedVendor);
    }
    // Convert Entity into Response DTO
    private VendorResponse mapToResponse(Vendor vendor) {

        return new VendorResponse(
                vendor.getVendorId(),
                vendor.getVendorName(),
                vendor.getGstNumber(),
                vendor.getPhone(),
                vendor.getAddress(),
                vendor.getPlace(),
                vendor.getActive(),
                vendor.getCreatedAt(),
                vendor.getUpdatedAt()
        );
    }

    private String normalizeGst(String gstNumber) {

        if (gstNumber == null || gstNumber.isBlank()) {
            return null;
        }

        return gstNumber.trim().toUpperCase();
    }

    private String normalizeOptional(String value) {

        if (value == null || value.isBlank()) {
            return null;
        }

        return value.trim();
    }
}

