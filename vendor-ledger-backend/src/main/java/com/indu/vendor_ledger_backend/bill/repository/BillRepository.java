package com.indu.vendor_ledger_backend.bill.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import com.indu.vendor_ledger_backend.bill.entity.Bill;

@Repository
public interface BillRepository extends JpaRepository<Bill, Long> {

    // Get all bills belonging to a particular vendor
    List<Bill> findByVendorVendorId(Long vendorId);

    // Check whether an invoice number already exists for a vendor
    boolean existsByVendorVendorIdAndInvoiceNumberIgnoreCase(
            Long vendorId,
            String invoiceNumber
    );

    // Get bills based on their processing status
    List<Bill> findByStatus(
            com.indu.vendor_ledger_backend.bill.entity.BillStatus status
    );

    // Count bills by status
    long countByStatus(
            com.indu.vendor_ledger_backend.bill.entity.BillStatus status
    );
}

