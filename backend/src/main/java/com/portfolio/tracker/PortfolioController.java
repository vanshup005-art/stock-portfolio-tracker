package com.portfolio.tracker;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.fasterxml.jackson.databind.JsonNode;
import com.portfolio.tracker.dto.PortfolioRequest;
import com.portfolio.tracker.dto.TradeRequest;
import com.portfolio.tracker.model.Portfolio;
import com.portfolio.tracker.model.Trade;
import com.portfolio.tracker.repository.PortfolioRepository;
import com.portfolio.tracker.repository.StockRepository;
import com.portfolio.tracker.repository.TradeRepository;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api/portfolios")
public class PortfolioController {

    private final PortfolioRepository portfolios;
    private final TradeRepository trades;
    private final StockRepository stocks;
    private final DashboardService dashboard;

    public PortfolioController(PortfolioRepository portfolios, TradeRepository trades,
                               StockRepository stocks, DashboardService dashboard) {
        this.portfolios = portfolios;
        this.trades = trades;
        this.stocks = stocks;
        this.dashboard = dashboard;
    }

    @GetMapping
    public List<Portfolio> list() {
        return portfolios.findAll();
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Portfolio create(@Valid @RequestBody PortfolioRequest req) {
        Portfolio p = new Portfolio();
        p.setPortfolioName(req.portfolioName().trim());
        if (req.baseCurrency() != null) {
            p.setBaseCurrency(req.baseCurrency().toUpperCase());
        }
        return portfolios.save(p);
    }

    @GetMapping("/{id}/trades")
    public List<Trade> listTrades(@PathVariable Long id) {
        requirePortfolio(id);
        return trades.findByPortfolioIdOrderByTradeDateAscIdAsc(id);
    }

    @PostMapping("/{id}/trades")
    @ResponseStatus(HttpStatus.CREATED)
    public Trade addTrade(@PathVariable Long id, @Valid @RequestBody TradeRequest req) {
        requirePortfolio(id);
        String symbol = req.symbol().trim().toUpperCase();
        if (!stocks.existsById(symbol)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                    "Unknown symbol " + symbol + ". Add it with POST /api/stocks first.");
        }

        Trade t = new Trade();
        t.setPortfolioId(id);
        t.setSymbol(symbol);
        t.setTradeType(req.tradeType());
        t.setQuantity(req.quantity());
        t.setPrice(req.price());
        t.setFees(req.fees() == null ? BigDecimal.ZERO : req.fees());
        t.setTradeDate(req.tradeDate());

        List<Trade> all = new ArrayList<>(trades.findByPortfolioIdOrderByTradeDateAscIdAsc(id));
        all.add(t);
        HoldingsCheck.assertValid(all);
        return trades.save(t);
    }

    @DeleteMapping("/{id}/trades/{tradeId}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void deleteTrade(@PathVariable Long id, @PathVariable Long tradeId) {
        requirePortfolio(id);
        Trade target = trades.findById(tradeId)
                .filter(t -> t.getPortfolioId().equals(id))
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Trade " + tradeId + " not found"));

        List<Trade> remaining = new ArrayList<>(trades.findByPortfolioIdOrderByTradeDateAscIdAsc(id));
        remaining.removeIf(t -> t.getId().equals(tradeId));
        HoldingsCheck.assertValid(remaining);   // deleting a BUY must not leave a SELL without shares
        trades.delete(target);
    }

    @GetMapping("/{id}/dashboard")
    public JsonNode dashboard(@PathVariable Long id, @RequestParam(defaultValue = "1y") String period) {
        requirePortfolio(id);
        return dashboard.build(id, period);
    }

    private void requirePortfolio(Long id) {
        if (!portfolios.existsById(id)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Portfolio " + id + " not found");
        }
    }
}
