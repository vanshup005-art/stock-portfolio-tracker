package com.portfolio.tracker;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import com.portfolio.tracker.model.Portfolio;
import com.portfolio.tracker.repository.PortfolioRepository;
import com.portfolio.tracker.repository.StockRepository;
import com.portfolio.tracker.repository.TradeRepository;

/** Checks that the entities map correctly to the tables and the demo data was loaded. */
@SpringBootTest(properties = "spring.datasource.url=jdbc:h2:mem:testdb;MODE=MySQL;DB_CLOSE_DELAY=-1")
class DemoDataLoaderTests {

    @Autowired
    private StockRepository stocks;

    @Autowired
    private PortfolioRepository portfolios;

    @Autowired
    private TradeRepository trades;

    @Test
    void demoDataIsLoaded() {
        assertEquals(7, stocks.count());
        assertEquals(1, portfolios.count());
        Portfolio demo = portfolios.findAll().get(0);
        assertEquals("INR", demo.getBaseCurrency());
        assertEquals(6, trades.findByPortfolioIdOrderByTradeDateAscIdAsc(demo.getId()).size());
    }
}
