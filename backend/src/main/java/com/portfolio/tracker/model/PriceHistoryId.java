package com.portfolio.tracker.model;

import java.io.Serializable;
import java.time.LocalDate;
import java.util.Objects;

/** Composite primary key of PriceHistory. */
public class PriceHistoryId implements Serializable {

    private String symbol;
    private LocalDate priceDate;

    public PriceHistoryId() {
    }

    public PriceHistoryId(String symbol, LocalDate priceDate) {
        this.symbol = symbol;
        this.priceDate = priceDate;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) {
            return true;
        }
        if (!(o instanceof PriceHistoryId)) {
            return false;
        }
        PriceHistoryId other = (PriceHistoryId) o;
        return Objects.equals(symbol, other.symbol) && Objects.equals(priceDate, other.priceDate);
    }

    @Override
    public int hashCode() {
        return Objects.hash(symbol, priceDate);
    }
}
