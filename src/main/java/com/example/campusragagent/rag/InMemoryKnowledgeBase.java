package com.example.campusragagent.rag;

import org.springframework.stereotype.Component;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

@Component
@ConditionalOnProperty(name = "kb.mode", havingValue = "in-memory", matchIfMissing = true)
public class InMemoryKnowledgeBase implements KnowledgeBase {

    // 每个 chunk 的字符长度。MVP 先用固定长度，后续可升级为语义切分。
    private static final int DEFAULT_CHUNK_SIZE = 320;
    // 每次检索返回前 K 个最相关片段。
    private static final int DEFAULT_TOP_K = 3;
    // docId -> 文档切片列表。使用并发 Map，避免并发请求时结构损坏。
    private final Map<String, List<DocumentChunk>> docStore = new ConcurrentHashMap<>();

    @Override
    public int ingest(String docId, String content) {
        List<DocumentChunk> chunks = splitByLength(docId, content, DEFAULT_CHUNK_SIZE);
        docStore.put(docId, chunks);
        return chunks.size();
    }

    @Override
    public List<DocumentChunk> retrieve(String query) {
        List<DocumentChunk> allChunks = docStore.values().stream()
                .flatMap(List::stream)
                .toList();

        // 简单打分检索：按 score 倒序取 Top-K；分数 <= 0 的片段直接过滤掉。
        return allChunks.stream()
                .map(chunk -> Map.entry(chunk, score(query, chunk.chunkText())))
                .sorted(Map.Entry.<DocumentChunk, Integer>comparingByValue(Comparator.reverseOrder()))
                .limit(DEFAULT_TOP_K)
                .filter(entry -> entry.getValue() > 0)
                .map(Map.Entry::getKey)
                .toList();
    }

    @Override
    public int documentCount() {
        return docStore.size();
    }

    private static List<DocumentChunk> splitByLength(String docId, String content, int chunkSize) {
        String normalized = content.replace("\r", "").trim();
        List<DocumentChunk> chunks = new ArrayList<>();
        // 固定窗口切分：MVP 阶段实现简单，便于先跑通 ingest -> retrieve 链路。
        for (int start = 0; start < normalized.length(); start += chunkSize) {
            int end = Math.min(start + chunkSize, normalized.length());
            chunks.add(new DocumentChunk(docId, normalized.substring(start, end)));
        }
        return chunks;
    }

    private static int score(String query, String chunkText) {
        String normalizedQuery = normalizeForSearch(query);
        String normalizedChunk = normalizeForSearch(chunkText);
        if (normalizedQuery.isBlank() || normalizedChunk.isBlank()) {
            return 0;
        }

        int hitScore = 0;

        // 完整问题命中加更高分，提高更精确片段的排序。
        if (normalizedChunk.contains(normalizedQuery)) {
            hitScore += 8;
        }

        // 英文/数字关键词命中：保持原有按词匹配能力。
        for (String token : normalizedQuery.split("\\s+")) {
            if (token.length() >= 2 && normalizedChunk.contains(token)) {
                hitScore += 2;
            }
        }

        // 中文二元切分命中：解决中文问题没有空格导致检索不到的问题。
        Set<String> biGrams = buildCjkNgrams(normalizedQuery, 2);
        int biGramMatches = 0;
        for (String gram : biGrams) {
            if (normalizedChunk.contains(gram)) {
                biGramMatches++;
            }
        }
        hitScore += Math.min(12, biGramMatches * 2);

        // 若二元命中较少，增加单字兜底，避免“表述不同但语义相关”完全漏检。
        if (biGramMatches == 0) {
            Set<String> uniGrams = buildCjkNgrams(normalizedQuery, 1);
            int uniGramMatches = 0;
            for (String gram : uniGrams) {
                if (normalizedChunk.contains(gram)) {
                    uniGramMatches++;
                }
            }
            hitScore += Math.min(6, uniGramMatches);
        }

        return hitScore;
    }

    private static String normalizeForSearch(String text) {
        StringBuilder sb = new StringBuilder(text.length());
        for (char c : text.toLowerCase(Locale.ROOT).toCharArray()) {
            if (Character.isLetterOrDigit(c) || isCjk(c)) {
                sb.append(c);
            } else {
                sb.append(' ');
            }
        }
        return sb.toString().trim().replaceAll("\\s+", " ");
    }

    private static Set<String> buildCjkNgrams(String text, int n) {
        Set<String> grams = new LinkedHashSet<>();
        StringBuilder cjkOnly = new StringBuilder(text.length());
        for (char c : text.toCharArray()) {
            if (isCjk(c)) {
                cjkOnly.append(c);
            }
        }
        String source = cjkOnly.toString();
        if (source.length() < n || n <= 0) {
            return grams;
        }
        for (int i = 0; i <= source.length() - n; i++) {
            grams.add(source.substring(i, i + n));
        }
        return grams;
    }

    private static boolean isCjk(char c) {
        Character.UnicodeBlock block = Character.UnicodeBlock.of(c);
        return block == Character.UnicodeBlock.CJK_UNIFIED_IDEOGRAPHS
                || block == Character.UnicodeBlock.CJK_UNIFIED_IDEOGRAPHS_EXTENSION_A
                || block == Character.UnicodeBlock.CJK_UNIFIED_IDEOGRAPHS_EXTENSION_B
                || block == Character.UnicodeBlock.CJK_COMPATIBILITY_IDEOGRAPHS;
    }
}
