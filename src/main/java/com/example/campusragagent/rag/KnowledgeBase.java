package com.example.campusragagent.rag;

import java.util.List;

public interface KnowledgeBase {

    int ingest(String docId, String content);

    List<DocumentChunk> retrieve(String query);

    int documentCount();
}
