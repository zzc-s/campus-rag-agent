package com.example.campusragagent.dto;

import jakarta.validation.constraints.NotBlank;

// 聊天请求体：前端只需要传一个问题文本。
public record ChatRequest(@NotBlank(message = "question 不能为空") String question) {
}
