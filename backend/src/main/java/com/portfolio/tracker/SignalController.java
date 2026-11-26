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
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.fasterxml.jackson.databind.JsonNode;
import com.portfolio.tracker.model.BacktestResult;
import com.portfolio.tracker.model.SignalLog;
import com.portfolio.tracker.repository.BacktestResultRepository;
import com.portfolio.tracker.repository.SignalLogRepository;
import com.portfolio.tracker.repository.StockRepository;

/** Trading-signal simulation: runs a strategy in the Python service and stores what it found. */
@RestController
public class SignalController {

    private final AnalyticsClient analytics;
    private final StockRepository stocks;
    private final SignalLogRepository signals;
    private final BacktestResultRepository backtests;

    public SignalController(AnalyticsClient analytics, StockRepository stocks,
                            SignalLogRepository signals, BacktestResultRepository backtests) {
        this.analytics = analytics;
        this.stocks = stocks;
        this.signals = signals;
        this.backtests = backtests;
    }

    /** strategy = MA_CROSSOVER, RANDOM_FOREST or LSTM. */
    @GetMapping("/api/signals/{symbol}")
    public JsonNode run(@PathVariable String symbol,
                        @RequestParam(defaultValue = "MA_CROSSOVER") String strategy,
                        @RequestParam(defaultValue = "5y") String period) {
        if (!stocks.existsById(symbol)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND,
                    "Unknown symbol " + symbol + ". Add it with POST /api/stocks first.");
        }
        JsonNode result = analytics.get("/signals/{symbol}?strategy={strategy}&period={period}",
                symbol, strategy, period);
        store(symbol, result);
        return result;
    }

    @GetMapping("/api/signals/{symbol}/log")
    public List<SignalLog> signalLog(@PathVariable String symbol) {
        return signals.findTop20BySymbolOrderBySignalDateDescIdDesc(symbol);
    }

    @GetMapping("/api/backtests/{symbol}")
    public List<BacktestResult> backtestsFor(@PathVariable String symbol) {
        return backtests.findTop20BySymbolOrderByRunAtDesc(symbol);
    }

    /** Average Sharpe ratio and return per strategy, using a SQL GROUP BY. */
    @GetMapping("/api/backtests/leaderboard")
    public List<Map<String, Object>> leaderboard() {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Object[] row : backtests.strategyLeaderboard()) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("strategy", row[0]);
            m.put("avg_sharpe", row[1]);
            m.put("avg_return", row[2]);
            m.put("runs", row[3]);
            out.add(m);
        }
        return out;
    }

    private void store(String symbol, JsonNode r) {
        String strategy = r.path("strategy").asText();

        JsonNode latest = r.path("latest_signal");
        SignalLog log = new SignalLog();
        log.setSymbol(symbol);
        log.setSignalDate(LocalDate.parse(latest.path("date").asText()));
        log.setStrategy(strategy);
        log.setSignalType(latest.path("signal").asText());
        log.setConfidence(decimal(latest, "confidence", 4));
        signals.save(log);

        JsonNode b = r.path("backtest");
        BacktestResult bt = new BacktestResult();
        bt.setSymbol(symbol);
        bt.setStrategy(strategy);
        bt.setStartDate(LocalDate.parse(b.path("start_date").asText()));
        bt.setEndDate(LocalDate.parse(b.path("end_date").asText()));
        bt.setStrategyReturn(decimal(b, "strategy_return", 4));
        bt.setBenchmarkReturn(decimal(b, "benchmark_return", 4));
        bt.setSharpeRatio(decimal(b, "sharpe_ratio", 4));
        bt.setMaxDrawdown(decimal(b, "max_drawdown", 4));
        bt.setNumTrades(b.path("num_trades").asInt());
        backtests.save(bt);
    }

    private static BigDecimal decimal(JsonNode node, String field, int scale) {
        JsonNode v = node.get(field);
        if (v == null || v.isNull()) {
            return null;
        }
        return v.decimalValue().setScale(scale, RoundingMode.HALF_UP);
    }
}
