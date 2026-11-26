package com.portfolio.tracker.repository;

import java.util.List;

import org.springframework.data.jpa.repository.JpaRepository;

import com.portfolio.tracker.model.SignalLog;

public interface SignalLogRepository extends JpaRepository<SignalLog, Long> {

    List<SignalLog> findTop20BySymbolOrderBySignalDateDescIdDesc(String symbol);
}
