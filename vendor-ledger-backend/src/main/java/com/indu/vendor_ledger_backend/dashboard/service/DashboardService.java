package com.indu.vendor_ledger_backend.dashboard.service;




import org.springframework.stereotype.Service;

import com.indu.vendor_ledger_backend.dashboard.dto.DashboardSummaryResponse;
import com.indu.vendor_ledger_backend.vendor.repository.VendorRepository;

@Service
public class DashboardService {

    private final VendorRepository vendorRepository;

    public DashboardService(VendorRepository vendorRepository) {
        this.vendorRepository = vendorRepository;
    }

    public DashboardSummaryResponse getSummary() {

        long totalVendors = vendorRepository.count();

        long activeVendors = vendorRepository.countByActiveTrue();

        long inactiveVendors = vendorRepository.countByActiveFalse();

        return new DashboardSummaryResponse(
                totalVendors,
                activeVendors,
                inactiveVendors
        );
    }
}

