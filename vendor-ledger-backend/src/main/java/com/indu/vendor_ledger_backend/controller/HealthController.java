package com.indu.vendor_ledger_backend.controller;


import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@CrossOrigin(origins = "http://localhost:4200")
public class HealthController {

    @GetMapping("/api/health")
    public String health() {
    	System.out.println("Health check !!");
        return "Vendor Ledger Backend is running!";
    }
}

