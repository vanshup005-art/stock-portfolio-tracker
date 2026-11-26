package com.portfolio.tracker;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.fasterxml.jackson.databind.JsonNode;
import com.portfolio.tracker.model.PriceHistory;
import com.portfolio.tracker.repository.PriceHistoryRepository;
import com.portfolio.tracker.repository.StockRepository;

/** Live prices, price history and risk numbers for one stock (all calculated by the Python service). */
@RestController
@RequestMapping("/api/market")
public class MarketController {

    private final AnalyticsClient analytics;
    private final StockRepository stocks;
    private final PriceHistoryRepository prices;

    public MarketController(AnalyticsClient analytics, StockRepository stocks, PriceHistoryRepository prices) {
        this.analytics = analytics;
        this.stocks = stocks;
        this.prices = prices;
    }

    @GetMapping("/quote/{symbol}")
    public JsonNode quote(@PathVariable String symbol) {
        return analytics.get("/quote/{symbol}", symbol);
    }

    @GetMapping("/history/{symbol}")
    public JsonNode history(@PathVariable String symbol, @RequestParam(defaultValue = "1y") String period) {
        return analytics.get("/history/{symbol}?period={period}", symbol, period);
    }

    @GetMapping("/risk/{symbol}")
    public JsonNode risk(@PathVariable String symbol, @RequestParam(defaultValue = "1y") String period) {
        return analytics.get("/risk/{symbol}?period={period}", symbol, period);
    }

    /** Downloads price history through the Python service and stores it in the price_history table. */
    @PostMapping("/prices/{symbol}/refresh")
    public Map<String, Object> refresh(@PathVariable String symbol, @RequestParam(defaultValue = "1y") String period) {
        if (!stocks.existsById(symbol)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Unknown symbol " + symbol);
        }
        JsonNode h = analytics.get("/history/{symbol}?period={period}", symbol, period);
        JsonNode dates = h.get("dates");
        JsonNode close = h.get("close");
        JsonNode volume = h.get("volume");

        List<PriceHistory> rows = new ArrayList<>();
        for (int i = 0; i < dates.size(); i++) {
            PriceHistory p = new PriceHistory();
            p.setSymbol(symbol);
            p.setPriceDate(LocalDate.parse(dates.get(i).asText()));
            p.setClosePrice(BigDecimal.valueOf(close.get(i).asDouble()).setScale(2, RoundingMode.HALF_UP));
            p.setVolume(volume.get(i).asLong());
            rows.add(p);
        }
        prices.saveAll(rows);

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("symbol", symbol);
        out.put("rows_saved", rows.size());
        out.put("source", h.path("source").asText());
        return out;
    }
}
