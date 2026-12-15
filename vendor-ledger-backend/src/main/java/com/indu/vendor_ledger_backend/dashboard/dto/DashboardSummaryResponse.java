package com.indu.vendor_ledger_backend.dashboard.dto;


public class DashboardSummaryResponse {

    private long totalVendors;
    private long activeVendors;
    private long inactiveVendors;

    public DashboardSummaryResponse(
            long totalVendors,
            long activeVendors,
            long inactiveVendors) {
        this.totalVendors = totalVendors;
        this.activeVendors = activeVendors;
        this.inactiveVendors = inactiveVendors;
    }

    public long getTotalVendors() {
        return totalVendors;
    }

    public long getActiveVendors() {
        return activeVendors;
    }

    public long getInactiveVendors() {
        return inactiveVendors;
    }
}

