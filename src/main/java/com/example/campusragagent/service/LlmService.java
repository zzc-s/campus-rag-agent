package com.example.campusragagent.service;

import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.openai.OpenAiChatModel;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.Duration;

@Service
public class LlmService {

    // LangChain4j 的统一聊天模型接口，便于后续替换模型提供商。
    private final ChatModel chatLanguageModel;

    public LlmService(
            @Value("${llm.openai.api-key}") String apiKey,
            @Value("${llm.openai.base-url}") String baseUrl,
            @Value("${llm.openai.model}") String modelName,
            @Value("${llm.openai.timeout-seconds:120}") int timeoutSeconds
    ) {
        // 这些参数来自 application.yml / 环境变量。
        var builder = OpenAiChatModel.builder()
                .apiKey(apiKey)
                .baseUrl(baseUrl)
                .modelName(modelName);
        if (timeoutSeconds > 0) {
            builder.timeout(Duration.ofSeconds(timeoutSeconds));
        }
        this.chatLanguageModel = builder.build();
    }

    public String chat(String userMessage) {
        // 当前方法只封装“单轮聊天”，后续可扩展为带会话记忆的调用。
        return chatLanguageModel.chat(userMessage);
    }
}
