package com.portfolio.tracker;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.portfolio.tracker.model.Stock;
import com.portfolio.tracker.model.Trade;
import com.portfolio.tracker.repository.StockRepository;
import com.portfolio.tracker.repository.TradeRepository;

/** Builds the dashboard: sends the trades to the Python service, then adds company names and sector allocation. */
@Service
public class DashboardService {

    private final AnalyticsClient analytics;
    private final TradeRepository trades;
    private final StockRepository stocks;
    private final ObjectMapper mapper;

    public DashboardService(AnalyticsClient analytics, TradeRepository trades,
                            StockRepository stocks, ObjectMapper mapper) {
        this.analytics = analytics;
        this.trades = trades;
        this.stocks = stocks;
        this.mapper = mapper;
    }

    public JsonNode build(Long portfolioId, String period) {
        List<Trade> list = trades.findByPortfolioIdOrderByTradeDateAscIdAsc(portfolioId);
        if (list.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "This portfolio has no trades yet. Add a trade first.");
        }

        ObjectNode body = mapper.createObjectNode();
        ArrayNode tradeArray = body.putArray("trades");
        for (Trade t : list) {
            ObjectNode n = tradeArray.addObject();
            n.put("symbol", t.getSymbol());
            n.put("trade_type", t.getTradeType());
            n.put("quantity", t.getQuantity());
            n.put("price", t.getPrice());
            n.put("fees", t.getFees());
            n.put("trade_date", t.getTradeDate().toString());
        }
        body.put("period", period);

        JsonNode result = analytics.post("/portfolio/analyze", body);
        addCompanyAndSector((ObjectNode) result);
        return result;
    }

    private void addCompanyAndSector(ObjectNode result) {
        Map<String, Double> bySector = new LinkedHashMap<>();
        JsonNode holdings = result.get("holdings");
        if (holdings != null) {
            for (JsonNode h : holdings) {
                String symbol = h.get("symbol").asText();
                Optional<Stock> stock = stocks.findById(symbol);
                String sector = stock.map(Stock::getSector).orElse("Other");
                ((ObjectNode) h).put("company_name", stock.map(Stock::getCompanyName).orElse(symbol));
                bySector.merge(sector, h.get("market_value").asDouble(), Double::sum);
            }
        }
        ArrayNode out = result.putArray("sector_allocation");
        for (Map.Entry<String, Double> e : bySector.entrySet()) {
            ObjectNode o = out.addObject();
            o.put("sector", e.getKey());
            o.put("market_value", Math.round(e.getValue() * 100.0) / 100.0);
        }
    }
}
