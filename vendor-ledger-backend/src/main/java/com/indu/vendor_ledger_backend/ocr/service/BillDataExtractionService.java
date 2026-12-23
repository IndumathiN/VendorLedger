
package com.indu.vendor_ledger_backend.ocr.service;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.springframework.stereotype.Service;

import com.indu.vendor_ledger_backend.ocr.dto.BillExtractionResponse;
import com.indu.vendor_ledger_backend.ocr.dto.BillItemExtractionResponse;

@Service
public class BillDataExtractionService {

    private static final Pattern GSTIN_PATTERN = Pattern.compile(
        "\\b[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]\\b"
    );

    private static final Pattern AMOUNT_PATTERN = Pattern.compile(
        "\\b\\d{1,8}[,.]\\d{2,3}\\b"
    );

    public BillExtractionResponse extractBillData(String rawText) {

        BillExtractionResponse response =
                new BillExtractionResponse();

        if (rawText == null || rawText.isBlank()) {
            response.getWarnings().add(
                "No OCR text was received."
            );
            return response;
        }

        String text = rawText.toUpperCase();

        extractGstNumber(text, response);
        extractPlace(text, response);
        extractAmounts(text, response);
        extractItems(rawText, response);
        addMissingFieldWarnings(response);

        return response;
    }

    private void extractGstNumber(
            String text,
            BillExtractionResponse response) {

        Matcher matcher = GSTIN_PATTERN.matcher(text);

        if (matcher.find()) {
            response.setGstNumber(matcher.group());
        } else {
            response.getWarnings().add(
                "GST number could not be identified. Please verify manually."
            );
        }
    }

    private void extractPlace(
            String text,
            BillExtractionResponse response) {

        if (text.contains("TAMIL NADU")) {
            response.setPlace("Tamil Nadu");
        }
    }


private void extractAmounts(
        String text,
        BillExtractionResponse response) {

    String[] lines = text.split("\\R");

    // 1. Extract taxable subtotal from the tax summary.
    boolean taxableSectionFound = false;

    for (int i = 0; i < lines.length; i++) {

        if (lines[i].toUpperCase().contains("TAXABLE")) {
            taxableSectionFound = true;
            continue;
        }

        if (taxableSectionFound) {

            Matcher amountMatcher =
                AMOUNT_PATTERN.matcher(lines[i]);

            if (amountMatcher.find()) {
                response.setSubtotal(
                    toBigDecimal(amountMatcher.group())
                );
                break;
            }
        }
    }

    // 2. Extract total tax from the tax summary Total row.
    // The final amount on this row should be the total tax.
    Pattern taxTotalPattern = Pattern.compile(
        "(?i)^\\s*TOTAL\\s*:\\s*(.*)$"
    );

    for (String line : lines) {

        Matcher totalLineMatcher =
            taxTotalPattern.matcher(line);

        if (totalLineMatcher.find()) {

            Matcher amounts =
                AMOUNT_PATTERN.matcher(totalLineMatcher.group(1));

            String lastAmount = null;

            while (amounts.find()) {
                lastAmount = amounts.group();
            }

            if (lastAmount != null) {
                response.setTaxAmount(
                    toBigDecimal(lastAmount)
                );
                break;
            }
        }
    }

    // 3. Extract round-off.
    Pattern roundOffPattern = Pattern.compile(
        "(?i)ROUNDED\\s*OFF[^\\d\\n]*([+-]?\\d+[,.]\\d{2,3})"
    );

    Matcher roundMatcher = roundOffPattern.matcher(text);

    if (roundMatcher.find()) {
        response.setRoundOff(
            toBigDecimal(roundMatcher.group(1))
        );
    }

    // 4. Derive total only when all three components
    // have been extracted.
    if (response.getSubtotal() != null
            && response.getTaxAmount() != null
            && response.getRoundOff() != null) {

        BigDecimal total = response.getSubtotal()
            .add(response.getTaxAmount())
            .add(response.getRoundOff());

        response.setTotalAmount(total);

        response.getWarnings().add(
            "Final total was calculated from subtotal, tax and round-off. Verify against original invoice."
        );
    }
}



private void extractItems(
        String rawText,
        BillExtractionResponse response) {

    String[] lines = rawText.split("\\R");

    for (String line : lines) {

        // Only process rows beginning with an item number.
        Matcher rowMatcher = Pattern.compile(
            "^\\s*\\d+\\s+(.+)$"
        ).matcher(line);

        if (!rowMatcher.find()) {
            continue;
        }

        String row = rowMatcher.group(1).trim();

        // Identify the HSN code to separate description from
        // the remaining invoice columns.
        Matcher hsnMatcher = Pattern.compile(
            "\\b\\d{8}\\b"
        ).matcher(row);

        String description;

        if (hsnMatcher.find()) {
            description = row.substring(
                0, hsnMatcher.start()
            );
        } else {
            continue;
        }

        // Remove trailing price information from description.
        description = description.replaceAll(
            "(?i)\\s+RS\\.?\\s*:?\\s*\\d+(?:\\.\\d+)?\\s*$",
            ""
        );

        description = description.replaceAll(
            "\\s+\\d{1,6}\\.\\d{2,3}\\s*$",
            ""
        );

        description = description.trim();

        // Find the last decimal amount on the invoice row.
        Matcher amountMatcher =
            AMOUNT_PATTERN.matcher(row);

        String lastAmount = null;

        while (amountMatcher.find()) {
            lastAmount = amountMatcher.group();
        }

        if (description.isBlank() || lastAmount == null) {
            continue;
        }

        BillItemExtractionResponse item =
            new BillItemExtractionResponse();

        item.setItemName(description);
        item.setAmount(toBigDecimal(lastAmount));

        response.getItems().add(item);
    }

    if (response.getItems().isEmpty()) {
        response.getWarnings().add(
            "Invoice items could not be identified reliably."
        );
    }
    if (!response.getItems().isEmpty()) {
        response.getWarnings().add(
            "Please verify item descriptions, quantities and amounts against the original invoice."
        );
    }
}

public BillExtractionResponse extractBillData(
        String headerText,
        String itemsText,
        String totalsText) {

    BillExtractionResponse response =
            new BillExtractionResponse();

    String header = headerText == null ? "" : headerText;
    String items = itemsText == null ? "" : itemsText;
    String totals = totalsText == null ? "" : totalsText;

    // Extract fields from the header.
    extractVendorCandidate(header, response);
    extractInvoiceNumber(header, response);
    extractDateCandidate(header, response);
    extractGstCandidate(header, response);
    extractPlace(header, response);

    // Extract financial fields from the item region,
    // which contains the tax summary in this invoice.
    extractItems(items, response);
    extractAmounts(items + "\n" + totals, response);

    addMissingFieldWarnings(response);

    return response;
}

private void extractVendorCandidate(
        String header,
        BillExtractionResponse response) {

    for (String line : header.split("\\R")) {

        String normalized = line.trim();

        if (normalized.matches("(?i).*&\\s*CO\\b.*")) {

            normalized = normalized.replaceAll(
                "\\s+\\d{4}-\\d{4}.*$", ""
            );

            response.setVendorName(normalized);
            response.getWarnings().add(
                "Vendor name is an OCR candidate. Verify spelling against the vendor master."
            );
            return;
        }
    }
}

private void extractInvoiceNumber(
        String header,
        BillExtractionResponse response) {

    Pattern invoicePattern = Pattern.compile(
        "(?i)(?<![A-Z0-9])[A-Z]{1,3}\\s*\\d{4,8}(?!\\d)"
    );

    String[] lines = header.split("\\R");

    String bestCandidate = null;

    for (String line : lines) {

        String cleanedLine = line.trim();

        // Ignore vendor name and financial-year lines
        if (cleanedLine.contains("& CO")
                || cleanedLine.matches(".*20\\d{2}\\s*[-/]\\s*\\d{2,4}.*")) {
            continue;
        }

        Matcher matcher = invoicePattern.matcher(cleanedLine);

        while (matcher.find()) {

            String candidate = matcher.group()
                    .replaceAll("\\s+", "")
                    .toUpperCase();

            // Prefer candidates containing at least 5 digits
            long digitCount = candidate.chars()
                    .filter(Character::isDigit)
                    .count();

            if (digitCount >= 5) {
                bestCandidate = candidate;
                break;
            }

            if (bestCandidate == null) {
                bestCandidate = candidate;
            }
        }

        if (bestCandidate != null) {
            break;
        }
    }

    if (bestCandidate != null) {
        response.setInvoiceNumber(bestCandidate);
    } else {
        response.getWarnings().add(
            "Invoice number could not be reliably identified. Verify manually."
        );
    }
}

private void extractDateCandidate(
        String header,
        BillExtractionResponse response) {

    // Accept common printed invoice date formats.
    Matcher matcher = Pattern.compile(
        "(?i)\\b\\d{1,2}[-/ ](?:JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[-/ ]\\d{2,4}\\b"
    ).matcher(header);

    if (matcher.find()) {
        String candidate = matcher.group();

        try {
            response.setBillDate(
                java.time.LocalDate.parse(
                    candidate,
                    java.time.format.DateTimeFormatter
                        .ofPattern("d-MMM-yy",
                            java.util.Locale.ENGLISH)
                )
            );
        } catch (Exception ex) {
            response.getWarnings().add(
                "Date candidate needs manual verification."
            );
        }
    }
}

private void extractGstCandidate(
        String header,
        BillExtractionResponse response) {

    Matcher matcher = Pattern.compile(
        "(?i)GSTIN/UIN\\s*:\\s*([^\\r\\n]+)"
    ).matcher(header);

    if (matcher.find()) {

        String candidate = matcher.group(1)
            .replaceAll("[^A-Z0-9]", "")
            .toUpperCase();

        response.setGstNumberCandidate(candidate);

        // Only populate gstNumber when it is a valid GSTIN.
        Matcher validGstin = GSTIN_PATTERN.matcher(candidate);

        if (validGstin.matches()) {
            response.setGstNumber(candidate);
        } else {
            response.getWarnings().add(
                "GSTIN candidate detected but failed validation. Verify against the vendor's registered GSTIN."
            );
        }
    }
}



    private BigDecimal toBigDecimal(String value) {

        try {
            return new BigDecimal(
                value.replace(",", "")
            );
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private void addMissingFieldWarnings(
            BillExtractionResponse response) {

        if (response.getVendorName() == null) {
            response.getWarnings().add(
                "Vendor name requires manual verification."
            );
        }

        if (response.getInvoiceNumber() == null) {
            response.getWarnings().add(
                "Invoice number requires manual verification."
            );
        }

        if (response.getBillDate() == null) {
            response.getWarnings().add(
                "Invoice date requires manual verification."
            );
        }

        if (response.getSubtotal() == null) {
            response.getWarnings().add(
                "Subtotal could not be identified reliably."
            );
        }

        if (response.getTaxAmount() == null) {
            response.getWarnings().add(
                "Tax amount requires manual verification."
            );
        }

        if (response.getTotalAmount() == null) {
            response.getWarnings().add(
                "Final invoice total requires manual verification."
            );
        }
        
        if (response.getGstNumber() == null) {
            response.getWarnings().add(
                response.getGstNumberCandidate() != null
                    ? "GSTIN candidate requires manual verification."
                    : "GST number could not be identified."
            );
        }
    }
}
