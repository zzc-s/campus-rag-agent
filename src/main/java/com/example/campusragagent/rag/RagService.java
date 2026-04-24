package com.example.campusragagent.rag;

import com.example.campusragagent.dto.ChatResponse;
import com.example.campusragagent.service.LlmService;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class RagService {

    private final KnowledgeBase knowledgeBase;
    private final LlmService llmService;

    public RagService(KnowledgeBase knowledgeBase, LlmService llmService) {
        this.knowledgeBase = knowledgeBase;
        this.llmService = llmService;
    }

    public int ingest(String docId, String content) {
        return knowledgeBase.ingest(docId, content);
    }

    public ChatResponse ask(String question) {
        return askWithConversationContext(question, "");
    }

    public ChatResponse askWithConversationContext(String question, String conversationContext) {
        // 1) 先从知识库里检索与问题最相关的片段。
        List<DocumentChunk> references = knowledgeBase.retrieve(question);
        if (references.isEmpty()) {
            return new ChatResponse(
                    "知识库中没有足够信息回答该问题。请先导入相关文档。",
                    List.of()
            );
        }

        // 2) 把检索结果拼成上下文，约束模型“只根据资料回答”。
        String context = buildContext(references);
        String prompt = """
                你是一个严谨的校园知识库助手，请严格遵循以下规则：
                1) 只能依据“资料片段”回答，不得使用外部常识补全。
                2) 若资料不足以支撑结论，直接回答“根据当前资料无法确定”。
                3) 优先给出简洁、可执行的答案，避免冗长。
                4) 不输出你未在资料中看到的时间、地点、数字或专有名词。

                历史对话（仅用于理解代词和上下文，不可作为事实依据）：
                %s

                资料片段：
                %s

                用户问题：
                %s

                输出要求：
                - 先给出“回答：...”
                - 若有明确依据，再给出“依据：...”并引用关键词
                """.formatted(conversationContext, context, question);

        // 3) 让 LLM 基于上下文生成答案。
        String answer = llmService.chat(prompt);
        // 4) 把引用片段回传给前端，方便核对答案来源。
        List<String> refTexts = references.stream()
                .map(chunk -> "[" + chunk.docId() + "] " + chunk.chunkText())
                .toList();

        return new ChatResponse(answer, refTexts);
    }

    private static String buildContext(List<DocumentChunk> chunks) {
        StringBuilder sb = new StringBuilder();
        // 文档名 + 文本的结构便于提示词中引用来源。
        for (DocumentChunk chunk : chunks) {
            sb.append("[").append(chunk.docId()).append("] ")
                    .append(chunk.chunkText())
                    .append("\n---\n");
        }
        return sb.toString();
    }
}
