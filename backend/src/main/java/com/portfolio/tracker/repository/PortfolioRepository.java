package com.portfolio.tracker.repository;

import org.springframework.data.jpa.repository.JpaRepository;

import com.portfolio.tracker.model.Portfolio;

public interface PortfolioRepository extends JpaRepository<Portfolio, Long> {
}
