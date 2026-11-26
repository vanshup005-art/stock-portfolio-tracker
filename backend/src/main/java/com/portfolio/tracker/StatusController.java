package com.portfolio.tracker;

import java.util.LinkedHashMap;
import java.util.Map;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Quick check that the backend is running and can reach the Python service. */
@RestController
@RequestMapping("/api")
public class StatusController {

    private final AnalyticsClient analytics;

    public StatusController(AnalyticsClient analytics) {
        this.analytics = analytics;
    }

    @GetMapping("/status")
    public Map<String, String> status() {
        Map<String, String> result = new LinkedHashMap<>();
        result.put("backend", "ok");
        try {
            analytics.get("/health");
            result.put("analytics", "ok");
        } catch (Exception e) {
            result.put("analytics", "unreachable - is the Python service running on port 8000?");
        }
        return result;
    }
}
