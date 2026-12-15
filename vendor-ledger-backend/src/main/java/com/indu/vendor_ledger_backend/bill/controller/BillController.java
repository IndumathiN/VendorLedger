package com.indu.vendor_ledger_backend.bill.controller;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import com.indu.vendor_ledger_backend.bill.dto.BillRequest;
import com.indu.vendor_ledger_backend.bill.dto.BillResponse;
import com.indu.vendor_ledger_backend.bill.service.BillService;

import jakarta.validation.Valid;

import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.http.MediaType;

@RestController
@RequestMapping("/api/bills")
@CrossOrigin(origins = "http://localhost:4200")
public class BillController {

    private final BillService billService;

    public BillController(BillService billService) {
        this.billService = billService;
    }

    // Create a bill
    @PostMapping
    public ResponseEntity<BillResponse> createBill(
            @Valid @RequestBody BillRequest request) {

        BillResponse response = billService.createBill(request);

        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(response);
    }
    
 // Get all bills
    @GetMapping
    public ResponseEntity<List<BillResponse>> getAllBills() {

        return ResponseEntity.ok(billService.getAllBills());
    }

    // Get bill by ID
    @GetMapping("/{id}")
    public ResponseEntity<BillResponse> getBillById(
            @PathVariable Long id) {

        return ResponseEntity.ok(billService.getBillById(id));
    }

    // Get bills by vendor
    @GetMapping("/vendor/{vendorId}")
    public ResponseEntity<List<BillResponse>> getBillsByVendor(
            @PathVariable Long vendorId) {

        return ResponseEntity.ok(
                billService.getBillsByVendor(vendorId));
    }
    

	@PostMapping(
	    value = "/upload",
	    consumes = MediaType.MULTIPART_FORM_DATA_VALUE
	)
	public ResponseEntity<BillResponse> uploadBill(
	        @RequestParam("vendorId") Long vendorId,
	        @RequestParam("file") MultipartFile file) {
	
	    BillResponse response =
	            billService.uploadBill(vendorId, file);
	
	    return ResponseEntity
	            .status(HttpStatus.CREATED)
	            .body(response);
	}

}

