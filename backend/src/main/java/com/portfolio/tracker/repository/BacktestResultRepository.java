package com.portfolio.tracker.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

import com.portfolio.tracker.model.BacktestResult;

public interface BacktestResultRepository extends JpaRepository<BacktestResult, Long> {

    List<BacktestResult> findTop20BySymbolOrderByRunAtDesc(String symbol);

    /** One row per strategy: [strategy, average Sharpe, average return, number of runs]. */
    @Query("SELECT b.strategy, AVG(b.sharpeRatio), AVG(b.strategyReturn), COUNT(b) "
            + "FROM BacktestResult b GROUP BY b.strategy ORDER BY AVG(b.sharpeRatio) DESC")
    List<Object[]> strategyLeaderboard();
}
