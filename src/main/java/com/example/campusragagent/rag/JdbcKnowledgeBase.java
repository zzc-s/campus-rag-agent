package com.example.campusragagent.rag;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

@Component
@ConditionalOnProperty(name = "kb.mode", havingValue = "jdbc")
public class JdbcKnowledgeBase implements KnowledgeBase {

    private static final int DEFAULT_CHUNK_SIZE = 320;
    private static final int DEFAULT_TOP_K = 3;

    private final JdbcTemplate jdbcTemplate;

    public JdbcKnowledgeBase(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
        initSchema();
    }

    @Override
    public int ingest(String docId, String content) {
        List<DocumentChunk> chunks = splitByLength(docId, content, DEFAULT_CHUNK_SIZE);

        jdbcTemplate.update("insert into kb_document(doc_id) values (?) on conflict (doc_id) do nothing", docId);
        jdbcTemplate.update("delete from kb_chunk where doc_id = ?", docId);
        for (DocumentChunk chunk : chunks) {
            jdbcTemplate.update("insert into kb_chunk(doc_id, chunk_text) values (?, ?)", chunk.docId(), chunk.chunkText());
        }
        return chunks.size();
    }

    @Override
    public List<DocumentChunk> retrieve(String query) {
        List<DocumentChunk> allChunks = jdbcTemplate.query(
                "select doc_id, chunk_text from kb_chunk",
                (rs, rowNum) -> new DocumentChunk(rs.getString("doc_id"), rs.getString("chunk_text"))
        );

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
        Integer count = jdbcTemplate.queryForObject("select count(*) from kb_document", Integer.class);
        return count == null ? 0 : count;
    }

    private void initSchema() {
        jdbcTemplate.execute("""
                create table if not exists kb_document(
                  doc_id varchar(128) primary key,
                  created_at timestamp default current_timestamp
                )
                """);
        jdbcTemplate.execute("""
                create table if not exists kb_chunk(
                  id bigserial primary key,
                  doc_id varchar(128) not null,
                  chunk_text text not null,
                  created_at timestamp default current_timestamp,
                  constraint fk_kb_chunk_doc foreign key (doc_id) references kb_document(doc_id) on delete cascade
                )
                """);
        jdbcTemplate.execute("create index if not exists idx_kb_chunk_doc on kb_chunk(doc_id)");
    }

    private static List<DocumentChunk> splitByLength(String docId, String content, int chunkSize) {
        String normalized = content.replace("\r", "").trim();
        List<DocumentChunk> chunks = new ArrayList<>();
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
        if (normalizedChunk.contains(normalizedQuery)) {
            hitScore += 8;
        }

        for (String token : normalizedQuery.split("\\s+")) {
            if (token.length() >= 2 && normalizedChunk.contains(token)) {
                hitScore += 2;
            }
        }

        Set<String> biGrams = buildCjkNgrams(normalizedQuery, 2);
        int biGramMatches = 0;
        for (String gram : biGrams) {
            if (normalizedChunk.contains(gram)) {
                biGramMatches++;
            }
        }
        hitScore += Math.min(12, biGramMatches * 2);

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
