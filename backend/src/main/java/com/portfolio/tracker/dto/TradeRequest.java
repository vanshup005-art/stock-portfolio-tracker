package com.portfolio.tracker.dto;

import java.math.BigDecimal;
import java.time.LocalDate;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PastOrPresent;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.PositiveOrZero;

/** JSON body for adding a trade. The portfolio comes from the URL, not the body. */
public record TradeRequest(
        @NotBlank String symbol,
        @NotNull @Pattern(regexp = "BUY|SELL", message = "tradeType must be BUY or SELL") String tradeType,
        @Positive int quantity,
        @NotNull @Positive BigDecimal price,
        @PositiveOrZero BigDecimal fees,
        @NotNull @PastOrPresent LocalDate tradeDate) {
}
