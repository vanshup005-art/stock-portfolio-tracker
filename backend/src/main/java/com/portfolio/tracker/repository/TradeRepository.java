package com.portfolio.tracker.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

import com.portfolio.tracker.model.Trade;

public interface TradeRepository extends JpaRepository<Trade, Long> {

    /** All trades of a portfolio, oldest first (the order the analytics service needs). */
    List<Trade> findByPortfolioIdOrderByTradeDateAscIdAsc(Long portfolioId);

    long countByPortfolioId(Long portfolioId);
}
