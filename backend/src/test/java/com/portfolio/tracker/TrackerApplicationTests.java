package com.portfolio.tracker;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

/** Starts the app on an in-memory database and checks that schema.sql created all six tables. */
@SpringBootTest(properties = "spring.datasource.url=jdbc:h2:mem:testdb;MODE=MySQL;DB_CLOSE_DELAY=-1")
class TrackerApplicationTests {

    @Autowired
    private JdbcTemplate jdbc;

    @Test
    void schemaCreatesAllTables() {
        List<String> found = jdbc.queryForList(
                "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA <> 'INFORMATION_SCHEMA'",
                String.class);
        List<String> expected = List.of("STOCK", "PORTFOLIO", "TRADE", "PRICE_HISTORY", "SIGNAL_LOG", "BACKTEST_RESULT");
        for (String table : expected) {
            assertTrue(found.stream().anyMatch(f -> f.equalsIgnoreCase(table)),
                    "Missing table " + table + ". Tables found: " + found);
        }
    }
}
