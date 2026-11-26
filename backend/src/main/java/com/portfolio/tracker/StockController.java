package com.portfolio.tracker;

import java.util.List;

import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.portfolio.tracker.dto.StockRequest;
import com.portfolio.tracker.model.Stock;
import com.portfolio.tracker.repository.StockRepository;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api/stocks")
public class StockController {

    private final StockRepository stocks;

    public StockController(StockRepository stocks) {
        this.stocks = stocks;
    }

    @GetMapping
    public List<Stock> list() {
        return stocks.findAll(Sort.by("symbol"));
    }

    @GetMapping("/{symbol}")
    public Stock get(@PathVariable String symbol) {
        return stocks.findById(symbol)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Unknown symbol " + symbol));
    }

    /** Adds a new stock so it can be traded and analysed, e.g. WIPRO.NS. */
    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Stock add(@Valid @RequestBody StockRequest req) {
        String symbol = req.symbol().trim().toUpperCase();
        if (stocks.existsById(symbol)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, symbol + " already exists");
        }
        Stock s = new Stock();
        s.setSymbol(symbol);
        s.setCompanyName(req.companyName().trim());
        s.setExchangeCode(req.exchangeCode() == null || req.exchangeCode().isBlank() ? "NSE" : req.exchangeCode());
        s.setSector(req.sector());
        return stocks.save(s);
    }
}
