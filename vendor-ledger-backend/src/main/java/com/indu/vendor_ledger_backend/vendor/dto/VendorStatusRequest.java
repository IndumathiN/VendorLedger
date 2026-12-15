package com.indu.vendor_ledger_backend.vendor.dto;


import jakarta.validation.constraints.NotNull;

public class VendorStatusRequest {

    @NotNull(message = "Active status is required")
    private Boolean active;

    public Boolean getActive() {
        return active;
    }

    public void setActive(Boolean active) {
        this.active = active;
    }
}
