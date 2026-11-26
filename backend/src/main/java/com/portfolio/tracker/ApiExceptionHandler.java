package com.portfolio.tracker;

import java.util.LinkedHashMap;
import java.util.Map;

import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

/** Turns every error into the same JSON shape: {"error": "message"}. The dashboard shows that message. */
@RestControllerAdvice
public class ApiExceptionHandler {

    private final ObjectMapper mapper;

    public ApiExceptionHandler(ObjectMapper mapper) {
        this.mapper = mapper;
    }

    private static Map<String, Object> error(String message) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("error", message);
        return body;
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> invalid(MethodArgumentNotValidException e) {
        Map<String, String> fields = new LinkedHashMap<>();
        for (FieldError f : e.getBindingResult().getFieldErrors()) {
            fields.put(f.getField(), f.getDefaultMessage());
        }
        Map<String, Object> body = error("Invalid input: " + fields);
        body.put("fields", fields);
        return ResponseEntity.badRequest().body(body);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<Map<String, Object>> unreadable(HttpMessageNotReadableException e) {
        return ResponseEntity.badRequest().body(error("Request body is not valid JSON, or a date/number has the wrong format."));
    }

    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Map<String, Object>> status(ResponseStatusException e) {
        return ResponseEntity.status(e.getStatusCode()).body(error(e.getReason()));
    }

    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<Map<String, Object>> integrity(DataIntegrityViolationException e) {
        return ResponseEntity.status(409).body(error("Database rule violated (duplicate or missing related record)."));
    }

    /** The Python service answered with an error (unknown symbol, not enough data, TensorFlow missing ...). */
    @ExceptionHandler(RestClientResponseException.class)
    public ResponseEntity<Map<String, Object>> analyticsError(RestClientResponseException e) {
        String message = e.getResponseBodyAsString();
        try {
            JsonNode detail = mapper.readTree(message).get("detail");
            if (detail != null) {
                message = detail.isTextual() ? detail.asText() : detail.toString();
            }
        } catch (Exception ignored) {
            // keep the raw body
        }
        int code = e.getStatusCode().value();
        boolean passThrough = code == 400 || code == 404 || code == 422 || code == 501;
        return ResponseEntity.status(passThrough ? code : 502).body(error(message));
    }

    /** The Python service is not running. */
    @ExceptionHandler(ResourceAccessException.class)
    public ResponseEntity<Map<String, Object>> analyticsDown(ResourceAccessException e) {
        return ResponseEntity.status(503).body(error(
                "Analytics service is not reachable. Start it with: python -m uvicorn main:app --port 8000"));
    }
}
