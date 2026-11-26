package com.portfolio.tracker;

import java.math.BigDecimal;
import java.time.LocalDate;

import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

import com.portfolio.tracker.model.Portfolio;
import com.portfolio.tracker.model.Stock;
import com.portfolio.tracker.model.Trade;
import com.portfolio.tracker.repository.PortfolioRepository;
import com.portfolio.tracker.repository.StockRepository;
import com.portfolio.tracker.repository.TradeRepository;

/**
 * Fills an empty database with the stock list and one demo portfolio.
 * It only inserts when a table is empty, so restarting the app never duplicates data.
 * Trade prices are illustrative demo values, not real market records.
 */
@Component
public class DemoDataLoader implements CommandLineRunner {

    private final StockRepository stocks;
    private final PortfolioRepository portfolios;
    private final TradeRepository trades;

    public DemoDataLoader(StockRepository stocks, PortfolioRepository portfolios, TradeRepository trades) {
        this.stocks = stocks;
        this.portfolios = portfolios;
        this.trades = trades;
    }

    @Override
    public void run(String... args) {
        if (stocks.count() == 0) {
            loadStocks();
        }
        if (portfolios.count() == 0) {
            loadDemoPortfolio();
        }
    }

    private void loadStocks() {
        addStock("RELIANCE.NS", "Reliance Industries Ltd", "Energy");
        addStock("TCS.NS", "Tata Consultancy Services Ltd", "IT");
        addStock("INFY.NS", "Infosys Ltd", "IT");
        addStock("HDFCBANK.NS", "HDFC Bank Ltd", "Banking");
        addStock("ICICIBANK.NS", "ICICI Bank Ltd", "Banking");
        addStock("ITC.NS", "ITC Ltd", "FMCG");
        addStock("^NSEI", "NIFTY 50 Index", "Index");
    }

    private void addStock(String symbol, String name, String sector) {
        Stock s = new Stock();
        s.setSymbol(symbol);
        s.setCompanyName(name);
        s.setExchangeCode("NSE");
        s.setSector(sector);
        stocks.save(s);
    }

    private void loadDemoPortfolio() {
        Portfolio p = new Portfolio();
        p.setPortfolioName("Demo Portfolio");
        p = portfolios.save(p);

        addTrade(p.getId(), "RELIANCE.NS", "BUY", 10, "2450.00", LocalDate.of(2025, 1, 15));
        addTrade(p.getId(), "TCS.NS", "BUY", 5, "3900.00", LocalDate.of(2025, 1, 20));
        addTrade(p.getId(), "INFY.NS", "BUY", 15, "1600.00", LocalDate.of(2025, 2, 3));
        addTrade(p.getId(), "HDFCBANK.NS", "BUY", 12, "1650.00", LocalDate.of(2025, 2, 10));
        addTrade(p.getId(), "ITC.NS", "BUY", 40, "440.00", LocalDate.of(2025, 3, 5));
        addTrade(p.getId(), "INFY.NS", "SELL", 5, "1750.00", LocalDate.of(2025, 6, 12));
    }

    private void addTrade(Long portfolioId, String symbol, String type, int qty, String price, LocalDate date) {
        Trade t = new Trade();
        t.setPortfolioId(portfolioId);
        t.setSymbol(symbol);
        t.setTradeType(type);
        t.setQuantity(qty);
        t.setPrice(new BigDecimal(price));
        t.setFees(new BigDecimal("20.00"));
        t.setTradeDate(date);
        trades.save(t);
    }
}
