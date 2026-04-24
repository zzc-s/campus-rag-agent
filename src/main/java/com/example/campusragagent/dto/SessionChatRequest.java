package com.example.campusragagent.dto;

import jakarta.validation.constraints.NotBlank;

// 会话请求：sessionId 用于区分会话，question 是本轮问题。
public record SessionChatRequest(
        @NotBlank(message = "sessionId 不能为空") String sessionId,
        @NotBlank(message = "question 不能为空") String question
) {
}
