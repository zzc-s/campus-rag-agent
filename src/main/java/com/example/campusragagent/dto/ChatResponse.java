package com.example.campusragagent.dto;

import java.util.List;

// 聊天响应体：answer 是最终回答，references 是可追溯的引用片段列表。
public record ChatResponse(String answer, List<String> references) {
}
