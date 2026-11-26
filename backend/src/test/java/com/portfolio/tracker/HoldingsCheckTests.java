package com.portfolio.tracker;

import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;

import com.portfolio.tracker.model.Trade;

class HoldingsCheckTests {

    private static Trade trade(String type, int qty, LocalDate date) {
        Trade t = new Trade();
        t.setSymbol("TCS.NS");
        t.setTradeType(type);
        t.setQuantity(qty);
        t.setPrice(new BigDecimal("100"));
        t.setTradeDate(date);
        return t;
    }

    @Test
    void sellingWhatYouOwnIsAllowed() {
        HoldingsCheck.assertValid(List.of(trade("BUY", 10, LocalDate.of(2025, 1, 1)),
                trade("SELL", 10, LocalDate.of(2025, 2, 1))));
    }

    @Test
    void sellingMoreThanOwnedIsRejected() {
        assertThrows(ResponseStatusException.class, () -> HoldingsCheck.assertValid(List.of(
                trade("BUY", 10, LocalDate.of(2025, 1, 1)),
                trade("SELL", 11, LocalDate.of(2025, 2, 1)))));
    }

    @Test
    void sellingBeforeBuyingIsRejected() {
        assertThrows(ResponseStatusException.class, () -> HoldingsCheck.assertValid(List.of(
                trade("SELL", 5, LocalDate.of(2025, 1, 1)),
                trade("BUY", 10, LocalDate.of(2025, 2, 1)))));
    }

    @Test
    void sameDayBuyAndSellIsAllowed() {
        HoldingsCheck.assertValid(List.of(trade("SELL", 5, LocalDate.of(2025, 1, 1)),
                trade("BUY", 5, LocalDate.of(2025, 1, 1))));
    }
}
