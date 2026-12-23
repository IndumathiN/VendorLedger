
package com.indu.vendor_ledger_backend.ocr.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

public class BillExtractionResponse {

    private String vendorName;
    private String invoiceNumber;
    private LocalDate billDate;
    private String gstNumber;
    private String place;

    private BigDecimal subtotal;
    private BigDecimal taxAmount;
    private BigDecimal roundOff;
    private BigDecimal totalAmount;

    private List<BillItemExtractionResponse> items =
            new ArrayList<>();

    private List<String> warnings = new ArrayList<>();
    
    private String gstNumberCandidate;

    public String getGstNumberCandidate() {
        return gstNumberCandidate;
    }

    public void setGstNumberCandidate(String gstNumberCandidate) {
        this.gstNumberCandidate = gstNumberCandidate;
    }
    
    public String getVendorName() {
        return vendorName;
    }

    public void setVendorName(String vendorName) {
        this.vendorName = vendorName;
    }

    public String getInvoiceNumber() {
        return invoiceNumber;
    }

    public void setInvoiceNumber(String invoiceNumber) {
        this.invoiceNumber = invoiceNumber;
    }

    public LocalDate getBillDate() {
        return billDate;
    }

    public void setBillDate(LocalDate billDate) {
        this.billDate = billDate;
    }

    public String getGstNumber() {
        return gstNumber;
    }

    public void setGstNumber(String gstNumber) {
        this.gstNumber = gstNumber;
    }

    public String getPlace() {
        return place;
    }

    public void setPlace(String place) {
        this.place = place;
    }

    public BigDecimal getSubtotal() {
        return subtotal;
    }

    public void setSubtotal(BigDecimal subtotal) {
        this.subtotal = subtotal;
    }

    public BigDecimal getTaxAmount() {
        return taxAmount;
    }

    public void setTaxAmount(BigDecimal taxAmount) {
        this.taxAmount = taxAmount;
    }

    public BigDecimal getRoundOff() {
        return roundOff;
    }

    public void setRoundOff(BigDecimal roundOff) {
        this.roundOff = roundOff;
    }

    public BigDecimal getTotalAmount() {
        return totalAmount;
    }

    public void setTotalAmount(BigDecimal totalAmount) {
        this.totalAmount = totalAmount;
    }

    public List<BillItemExtractionResponse> getItems() {
        return items;
    }

    public void setItems(
            List<BillItemExtractionResponse> items) {
        this.items = items;
    }

    public List<String> getWarnings() {
        return warnings;
    }

    public void setWarnings(List<String> warnings) {
        this.warnings = warnings;
    }
}
