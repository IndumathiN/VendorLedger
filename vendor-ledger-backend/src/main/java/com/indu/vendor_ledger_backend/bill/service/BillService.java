package com.indu.vendor_ledger_backend.bill.service;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.indu.vendor_ledger_backend.bill.dto.*;
import com.indu.vendor_ledger_backend.bill.entity.*;
import com.indu.vendor_ledger_backend.bill.repository.BillRepository;
import com.indu.vendor_ledger_backend.exception.DuplicateBillException;
import com.indu.vendor_ledger_backend.exception.ResourceNotFoundException;
import com.indu.vendor_ledger_backend.vendor.entity.Vendor;
import com.indu.vendor_ledger_backend.vendor.repository.VendorRepository;

import org.springframework.web.multipart.MultipartFile;

import com.indu.vendor_ledger_backend.storage.service.LocalBillStorageService;

@Service
public class BillService {

    private final BillRepository billRepository;
    private final VendorRepository vendorRepository;
    private final LocalBillStorageService storageService;

    public BillService(
            BillRepository billRepository,
            VendorRepository vendorRepository,
            LocalBillStorageService storageService) {

        this.billRepository = billRepository;
        this.vendorRepository = vendorRepository;
        this.storageService=storageService;
    }

    @Transactional
    public BillResponse createBill(BillRequest request) {

        // 1. Find vendor
        Vendor vendor = vendorRepository.findById(request.getVendorId())
                .orElseThrow(() ->
                    new ResourceNotFoundException("Vendor not found"));

        // 2. Normalize invoice number
        String invoiceNumber = request.getInvoiceNumber().trim();

        // 3. Check duplicate invoice for this vendor
        boolean duplicate =
                billRepository.existsByVendorVendorIdAndInvoiceNumberIgnoreCase(
                    vendor.getVendorId(),
                    invoiceNumber
                );

        if (duplicate) {
            throw new DuplicateBillException(
                "Invoice number " + invoiceNumber +
                " already exists for this vendor"
            );
        }

        // 4. Validate total amount
        BigDecimal calculatedTotal =
                request.getSubtotal().add(request.getTaxAmount());

        if (calculatedTotal.compareTo(request.getTotalAmount()) != 0) {
            throw new IllegalArgumentException(
                "Total amount must equal subtotal plus tax amount"
            );
        }

        // 5. Create bill
        Bill bill = new Bill();

        bill.setVendor(vendor);
        bill.setInvoiceNumber(invoiceNumber);
        bill.setBillDate(request.getBillDate());
        bill.setVendorNameSnapshot(vendor.getVendorName());
        bill.setGstNumberSnapshot(vendor.getGstNumber());
        bill.setPlace(request.getPlace());
        bill.setSubtotal(request.getSubtotal());
        bill.setTaxAmount(request.getTaxAmount());
        bill.setTotalAmount(request.getTotalAmount());

        // User has submitted reviewed bill information
        bill.setStatus(BillStatus.VERIFIED);

        // 6. Add bill items
        if (request.getItems() != null) {

            for (BillItemRequest itemRequest : request.getItems()) {

                BillItem item = new BillItem();

                item.setItemName(itemRequest.getItemName().trim());
                item.setQuantity(itemRequest.getQuantity());
                item.setUnitPrice(itemRequest.getUnitPrice());
                item.setAmount(itemRequest.getAmount());

                bill.addItem(item);
            }
        }

        // 7. Save bill and associated items
        Bill savedBill = billRepository.save(bill);

        // 8. Return response DTO
        return mapToResponse(savedBill);
    }
    
    @Transactional(readOnly = true)
    public List<BillResponse> getAllBills() {

        return billRepository.findAll()
                .stream()
                .map(this::mapToResponse)
                .toList();
    }

    @Transactional(readOnly = true)
    public BillResponse getBillById(Long billId) {

        Bill bill = billRepository.findById(billId)
                .orElseThrow(() ->
                    new ResourceNotFoundException("Bill not found"));

        return mapToResponse(bill);
    }

    @Transactional(readOnly = true)
    public List<BillResponse> getBillsByVendor(Long vendorId) {

        if (!vendorRepository.existsById(vendorId)) {
            throw new ResourceNotFoundException("Vendor not found");
        }

        return billRepository.findByVendorVendorId(vendorId)
                .stream()
                .map(this::mapToResponse)
                .toList();
    }
    
    //Upload bill method
	@Transactional
	public BillResponse uploadBill(
	        Long vendorId,
	        MultipartFile file) {
	
	    // 1. Validate vendor
	    Vendor vendor = vendorRepository.findById(vendorId)
	            .orElseThrow(() ->
	                new ResourceNotFoundException("Vendor not found"));
	
	    // 2. Store original file
	    String storageKey = storageService.storeFile(file);
	
	    // 3. Create bill record
	    Bill bill = new Bill();
	
	    bill.setVendor(vendor);
	    bill.setVendorNameSnapshot(vendor.getVendorName());
	    bill.setGstNumberSnapshot(vendor.getGstNumber());
	
	    bill.setOriginalFilename(file.getOriginalFilename());
	    bill.setContentType(file.getContentType());
	    bill.setFileSize(file.getSize());
	
	    bill.setStorageObjectKey(storageKey);
	    bill.setStatus(BillStatus.UPLOADED);
	
	    // 4. Save bill record
	    Bill savedBill = billRepository.save(bill);
	
	    // 5. Return response
	    return mapToResponse(savedBill);
	}
	//retrieve the bill entity to get file related info for preview
	public Bill getBillEntityById(Long billId) {

	    return billRepository.findById(billId)
	            .orElseThrow(() ->
	                    new ResourceNotFoundException("Bill not found with ID: " + billId)
	            );
	}
    private BillResponse mapToResponse(Bill bill) {

        BillResponse response = new BillResponse();

        response.setBillId(bill.getBillId());
        response.setVendorId(bill.getVendor().getVendorId());
        response.setVendorName(bill.getVendorNameSnapshot());
        response.setInvoiceNumber(bill.getInvoiceNumber());
        response.setBillDate(bill.getBillDate());
        response.setGstNumber(bill.getGstNumberSnapshot());
        response.setPlace(bill.getPlace());
        response.setSubtotal(bill.getSubtotal());
        response.setTaxAmount(bill.getTaxAmount());
        response.setTotalAmount(bill.getTotalAmount());
        response.setStatus(bill.getStatus());
        response.setUploadedAt(bill.getUploadedAt());

        List<BillItemResponse> itemResponses = new ArrayList<>();

        for (BillItem item : bill.getItems()) {

            BillItemResponse itemResponse = new BillItemResponse();

            itemResponse.setItemId(item.getItemId());
            itemResponse.setItemName(item.getItemName());
            itemResponse.setQuantity(item.getQuantity());
            itemResponse.setUnitPrice(item.getUnitPrice());
            itemResponse.setAmount(item.getAmount());

            itemResponses.add(itemResponse);
        }

        response.setItems(itemResponses);

        return response;
    }
}
