package com.example.campusragagent.dto;

import jakarta.validation.constraints.NotBlank;

// 文档导入请求体：docId 作为文档标识，content 是原始文本内容。
public record IngestRequest(
        @NotBlank(message = "docId 不能为空") String docId,
        @NotBlank(message = "content 不能为空") String content
) {
}
