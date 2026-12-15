package com.indu.vendor_ledger_backend.vendor.repository;


import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;

import com.indu.vendor_ledger_backend.vendor.entity.Vendor;

public interface VendorRepository
        extends JpaRepository<Vendor, Long> {

    Optional<Vendor> findByGstNumber(String gstNumber);

    boolean existsByGstNumber(String gstNumber);
    
    boolean existsByGstNumberAndVendorIdNot(
            String gstNumber, Long vendorId);
    
    long countByActiveTrue();

    long countByActiveFalse();
}

