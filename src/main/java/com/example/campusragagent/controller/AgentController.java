package com.example.campusragagent.controller;

import com.example.campusragagent.dto.ChatRequest;
import com.example.campusragagent.dto.ChatResponse;
import com.example.campusragagent.dto.IngestRequest;
import com.example.campusragagent.dto.SessionChatRequest;
import com.example.campusragagent.rag.KnowledgeBase;
import com.example.campusragagent.rag.RagService;
import com.example.campusragagent.service.ConversationMemoryService;
import com.example.campusragagent.service.DocumentUploadService;
import com.example.campusragagent.service.LlmService;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/agent")
public class AgentController {

    private final LlmService llmService;
    private final RagService ragService;
    private final ConversationMemoryService memoryService;
    private final DocumentUploadService documentUploadService;
    private final KnowledgeBase knowledgeBase;
    private final String llmBaseUrl;
    private final String llmModel;

    public AgentController(
            LlmService llmService,
            RagService ragService,
            ConversationMemoryService memoryService,
            DocumentUploadService documentUploadService,
            KnowledgeBase knowledgeBase,
            @Value("${llm.openai.base-url}") String llmBaseUrl,
            @Value("${llm.openai.model}") String llmModel
    ) {
        this.llmService = llmService;
        this.ragService = ragService;
        this.memoryService = memoryService;
        this.documentUploadService = documentUploadService;
        this.knowledgeBase = knowledgeBase;
        this.llmBaseUrl = llmBaseUrl;
        this.llmModel = llmModel;
    }

    // 用于快速确认服务是否存活，以及当前已导入了多少份文档。
    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of(
                "status", "ok",
                "documents", knowledgeBase.documentCount(),
                "llmBaseUrl", llmBaseUrl,
                "llmModel", llmModel
        );
    }

    // 纯 LLM 对话，不走知识库，适合先验证模型配置是否正确。
    @PostMapping("/chat")
    public ChatResponse chat(@Valid @RequestBody ChatRequest request) {
        return new ChatResponse(llmService.chat(request.question()), java.util.List.of());
    }

    // 多轮会话聊天：按 sessionId 保留最近若干轮记忆。
    @PostMapping("/chat/session")
    public ChatResponse chatWithSession(@Valid @RequestBody SessionChatRequest request) {
        String memoryContext = memoryService.toPromptContext(request.sessionId());
        String prompt = """
                你是校园问答助手。请结合历史对话保持上下文一致，但不要编造事实。

                历史对话：
                %s

                用户当前问题：
                %s
                """.formatted(memoryContext, request.question());
        String answer = llmService.chat(prompt);
        memoryService.appendTurn(request.sessionId(), request.question(), answer);
        return new ChatResponse(answer, List.of());
    }

    // 导入文档文本到内存知识库：内部会自动按长度切块，便于后续检索。
    @PostMapping("/ingest")
    public Map<String, Object> ingest(@Valid @RequestBody IngestRequest request) {
        int chunks = ragService.ingest(request.docId(), request.content());
        return Map.of("docId", request.docId(), "chunks", chunks);
    }

    // 上传 txt/md 文件并自动入库（与 ingest 等价，便于从页面选择文件）。
    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public Map<String, Object> upload(
            @RequestParam("file") MultipartFile file,
            @RequestParam(value = "docId", required = false) String docId
    ) throws IOException {
        DocumentUploadService.UploadPayload payload = documentUploadService.parseAndNormalize(file, docId);
        int chunks = ragService.ingest(payload.docId(), payload.content());
        return Map.of(
                "docId", payload.docId(),
                "chunks", chunks,
                "filename", payload.filename(),
                "bytes", payload.bytes()
        );
    }

    // RAG 问答：先检索相关片段，再让模型基于片段回答。
    @PostMapping("/ask")
    public ChatResponse ask(@Valid @RequestBody ChatRequest request) {
        return ragService.ask(request.question());
    }

    // 带会话记忆的 RAG 问答：历史对话只用于理解上下文，不作为事实来源。
    @PostMapping("/ask/session")
    public ChatResponse askWithSession(@Valid @RequestBody SessionChatRequest request) {
        String memoryContext = memoryService.toPromptContext(request.sessionId());
        ChatResponse response = ragService.askWithConversationContext(request.question(), memoryContext);
        memoryService.appendTurn(request.sessionId(), request.question(), response.answer());
        return response;
    }

    @GetMapping("/session/{sessionId}")
    public Map<String, Object> getSessionHistory(@PathVariable String sessionId) {
        List<String> history = memoryService.getHistory(sessionId);
        return Map.of(
                "sessionId", sessionId,
                "history", history,
                "lines", history.size()
        );
    }

    @PostMapping("/session/clear")
    public Map<String, Object> clearSession(@RequestParam String sessionId) {
        int removedLines = memoryService.clear(sessionId);
        return Map.of("sessionId", sessionId, "removedLines", removedLines);
    }
}
