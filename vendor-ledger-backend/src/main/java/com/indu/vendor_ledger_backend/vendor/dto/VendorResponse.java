package com.indu.vendor_ledger_backend.vendor.dto;
import java.time.LocalDateTime;

public class VendorResponse {

    private Long vendorId;
    private String vendorName;
    private String gstNumber;
    private String phone;
    private String address;
    private String place;
    private Boolean active;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;

    public VendorResponse(
            Long vendorId,
            String vendorName,
            String gstNumber,
            String phone,
            String address,
            String place,
            Boolean active,
            LocalDateTime createdAt,
            LocalDateTime updatedAt) {

        this.vendorId = vendorId;
        this.vendorName = vendorName;
        this.gstNumber = gstNumber;
        this.phone = phone;
        this.address = address;
        this.place = place;
        this.active = active;
        this.createdAt = createdAt;
        this.updatedAt = updatedAt;
    }

    public Long getVendorId() {
        return vendorId;
    }

    public String getVendorName() {
        return vendorName;
    }

    public String getGstNumber() {
        return gstNumber;
    }

    public String getPhone() {
        return phone;
    }

    public String getAddress() {
        return address;
    }

    public String getPlace() {
        return place;
    }
    
    public Boolean getActive() {
        return active;
    }
    
    public LocalDateTime getCreatedAt() {
        return createdAt;
    }

    public LocalDateTime getUpdatedAt() {
        return updatedAt;
    }
}

