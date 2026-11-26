package com.portfolio.tracker.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.portfolio.tracker.model.Stock;

public interface StockRepository extends JpaRepository<Stock, String> {
}
