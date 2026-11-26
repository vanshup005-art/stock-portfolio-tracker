package com.portfolio.tracker;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

/**
 * Thin wrapper around the Python analytics service (REST over HTTP).
 * Responses are passed through as JSON so the dashboard receives them unchanged.
 */
@Component
public class AnalyticsClient {

    private final RestClient client;

    public AnalyticsClient(@Value("${analytics.base-url}") String baseUrl) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(5_000);
        factory.setReadTimeout(180_000);   // LSTM training can take a couple of minutes
        this.client = RestClient.builder()
                .baseUrl(baseUrl)
                .requestFactory(factory)
                .build();
    }

    /** GET with URI template variables, e.g. get("/quote/{symbol}", "TCS.NS"). */
    public JsonNode get(String path, Object... uriVariables) {
        return client.get()
                .uri(path, uriVariables)
                .retrieve()
                .body(JsonNode.class);
    }

    /** POST a JSON body and return the JSON response. */
    public JsonNode post(String path, Object body) {
        return client.post()
                .uri(path)
                .body(body)
                .retrieve()
                .body(JsonNode.class);
    }
}
