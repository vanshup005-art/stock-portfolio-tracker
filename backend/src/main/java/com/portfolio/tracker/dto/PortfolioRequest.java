package com.portfolio.tracker.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** JSON body for creating a portfolio. */
public record PortfolioRequest(
        @NotBlank @Size(max = 80) String portfolioName,
        @Size(min = 3, max = 3) String baseCurrency) {
}
