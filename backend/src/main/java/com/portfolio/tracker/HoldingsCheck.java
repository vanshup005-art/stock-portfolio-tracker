package com.portfolio.tracker;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

import com.portfolio.tracker.model.Trade;

/**
 * Makes sure a list of trades never sells shares that were not owned at that date.
 * Same rule as the Python service (oldest first, BUY before SELL on the same day).
 */
public final class HoldingsCheck {

    private HoldingsCheck() {
    }

    public static void assertValid(List<Trade> all) {
        List<Trade> sorted = new ArrayList<>(all);
        sorted.sort(Comparator.comparing(Trade::getTradeDate)
                .thenComparingInt(t -> "BUY".equals(t.getTradeType()) ? 0 : 1));

        Map<String, Integer> held = new HashMap<>();
        for (Trade t : sorted) {
            int change = "BUY".equals(t.getTradeType()) ? t.getQuantity() : -t.getQuantity();
            int now = held.merge(t.getSymbol(), change, Integer::sum);
            if (now < 0) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "Cannot sell more " + t.getSymbol() + " than you hold on " + t.getTradeDate());
            }
        }
    }
}
