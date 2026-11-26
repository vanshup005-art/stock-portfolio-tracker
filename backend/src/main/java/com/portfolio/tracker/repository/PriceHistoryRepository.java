package com.portfolio.tracker.repository;

import java.util.List;
import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;

import com.portfolio.tracker.model.PriceHistory;
import com.portfolio.tracker.model.PriceHistoryId;

public interface PriceHistoryRepository extends JpaRepository<PriceHistory, PriceHistoryId> {

    List<PriceHistory> findBySymbolOrderByPriceDateAsc(String symbol);

    Optional<PriceHistory> findTopBySymbolOrderByPriceDateDesc(String symbol);
}
