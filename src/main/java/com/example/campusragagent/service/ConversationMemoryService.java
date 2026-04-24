package com.example.campusragagent.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Service
public class ConversationMemoryService {

    private final Map<String, Deque<String>> sessionMemory = new ConcurrentHashMap<>();
    private final int maxMemoryLines;

    public ConversationMemoryService(@Value("${agent.memory.max-lines:12}") int maxMemoryLines) {
        this.maxMemoryLines = maxMemoryLines;
    }

    public void appendTurn(String sessionId, String userQuestion, String assistantAnswer) {
        Deque<String> lines = sessionMemory.computeIfAbsent(sessionId, key -> new ArrayDeque<>());
        lines.addLast("用户: " + userQuestion);
        lines.addLast("助手: " + assistantAnswer);
        while (lines.size() > maxMemoryLines) {
            lines.removeFirst();
        }
    }

    public String toPromptContext(String sessionId) {
        Deque<String> lines = sessionMemory.get(sessionId);
        if (lines == null || lines.isEmpty()) {
            return "(无历史对话)";
        }
        return String.join("\n", lines);
    }

    public List<String> getHistory(String sessionId) {
        Deque<String> lines = sessionMemory.get(sessionId);
        if (lines == null) {
            return List.of();
        }
        return new ArrayList<>(lines);
    }

    public int clear(String sessionId) {
        Deque<String> removed = sessionMemory.remove(sessionId);
        return removed == null ? 0 : removed.size();
    }
}
