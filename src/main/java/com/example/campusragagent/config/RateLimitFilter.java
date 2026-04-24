package com.example.campusragagent.config;

import com.example.campusragagent.dto.ApiErrorResponse;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

@Component
@Order(Ordered.HIGHEST_PRECEDENCE + 10)
public class RateLimitFilter extends OncePerRequestFilter {

    private final int maxRequests;
    private final int windowSeconds;
    private final ObjectMapper objectMapper;
    private final ConcurrentHashMap<String, Deque<Long>> buckets = new ConcurrentHashMap<>();

    private static final Set<String> LIMITED_PREFIXES = Set.of(
            "/api/agent/chat",
            "/api/agent/ask",
            "/api/agent/ingest",
            "/api/agent/upload"
    );

    public RateLimitFilter(
            @Value("${agent.rate-limit.max-requests-per-minute:60}") int maxRequestsPerMinute,
            ObjectMapper objectMapper
    ) {
        this.maxRequests = Math.max(1, maxRequestsPerMinute);
        this.windowSeconds = 60;
        this.objectMapper = objectMapper;
    }

    @Override
    protected boolean shouldNotFilter(HttpServletRequest request) {
        String path = request.getRequestURI();
        return LIMITED_PREFIXES.stream().noneMatch(path::startsWith);
    }

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain
    ) throws ServletException, IOException {
        String key = clientKey(request) + ":" + request.getRequestURI();
        long now = System.currentTimeMillis();
        long windowMs = windowSeconds * 1000L;

        Deque<Long> deque = buckets.computeIfAbsent(key, k -> new ArrayDeque<>());
        synchronized (deque) {
            while (!deque.isEmpty() && deque.peekFirst() < now - windowMs) {
                deque.pollFirst();
            }
            if (deque.size() >= maxRequests) {
                response.setStatus(429);
                response.setContentType(MediaType.APPLICATION_JSON_VALUE);
                response.setCharacterEncoding("UTF-8");
                var body = ApiErrorResponse.of(
                        "RATE_LIMIT",
                        "请求过于频繁，请稍后再试（每分钟最多 " + maxRequests + " 次）。",
                        request.getRequestURI()
                );
                response.getWriter().write(objectMapper.writeValueAsString(body));
                return;
            }
            deque.addLast(now);
        }

        filterChain.doFilter(request, response);
    }

    private static String clientKey(HttpServletRequest request) {
        String forwarded = request.getHeader("X-Forwarded-For");
        if (forwarded != null && !forwarded.isBlank()) {
            return forwarded.split(",")[0].trim();
        }
        return request.getRemoteAddr() == null ? "unknown" : request.getRemoteAddr();
    }
}
