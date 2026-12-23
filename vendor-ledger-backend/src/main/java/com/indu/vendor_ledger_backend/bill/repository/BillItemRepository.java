package com.indu.vendor_ledger_backend.bill.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import com.indu.vendor_ledger_backend.bill.entity.BillItem;

@Repository
public interface BillItemRepository extends JpaRepository<BillItem, Long> {

    // Retrieve all items belonging to a bill
    List<BillItem> findByBillBillId(Long billId);

    // Count the number of items in a bill
    long countByBillBillId(Long billId);
}

