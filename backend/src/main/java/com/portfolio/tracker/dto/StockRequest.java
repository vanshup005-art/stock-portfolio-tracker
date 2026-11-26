package com.portfolio.tracker.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

/** JSON body for adding a stock, e.g. {"symbol":"WIPRO.NS","companyName":"Wipro Ltd","sector":"IT"}. */
public record StockRequest(
        @NotBlank @Pattern(regexp = "^[A-Za-z0-9.^&-]{1,20}$", message = "symbol looks invalid, e.g. TCS.NS") String symbol,
        @NotBlank @Size(max = 100) String companyName,
        @Size(max = 10) String exchangeCode,
        @Size(max = 50) String sector) {
}
