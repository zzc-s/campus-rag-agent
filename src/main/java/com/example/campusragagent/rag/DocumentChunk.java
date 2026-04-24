package com.example.campusragagent.rag;

// 知识库切片对象：每个切片都带有来源文档 docId，便于回答时引用来源。
public record DocumentChunk(String docId, String chunkText) {
}
