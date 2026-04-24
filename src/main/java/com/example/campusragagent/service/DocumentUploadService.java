package com.example.campusragagent.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

@Service
public class DocumentUploadService {

    private final long maxBytes;

    public DocumentUploadService(@Value("${agent.upload.max-bytes:5242880}") long maxBytes) {
        this.maxBytes = maxBytes;
    }

    public UploadPayload parseAndNormalize(MultipartFile file, String providedDocId) throws IOException {
        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("上传文件不能为空。");
        }
        if (file.getSize() > maxBytes) {
            throw new IllegalArgumentException("文件过大，最大允许 " + (maxBytes / 1024 / 1024) + " MB。");
        }
        String filename = file.getOriginalFilename() == null ? "unknown.txt" : file.getOriginalFilename();
        String ext = extensionOf(filename);
        if (!isSupported(ext)) {
            throw new IllegalArgumentException("暂不支持该文件类型: " + ext + "。当前支持: txt, md");
        }

        String content = new String(file.getBytes(), StandardCharsets.UTF_8).trim();
        if (content.isBlank()) {
            throw new IllegalArgumentException("上传文件内容为空。");
        }

        String docId = (providedDocId == null || providedDocId.isBlank())
                ? buildDocIdFromFilename(filename)
                : providedDocId.trim();
        return new UploadPayload(docId, filename, content, file.getSize());
    }

    private static String extensionOf(String filename) {
        int idx = filename.lastIndexOf('.');
        if (idx < 0 || idx == filename.length() - 1) {
            return "";
        }
        return filename.substring(idx + 1).toLowerCase(Locale.ROOT);
    }

    private static boolean isSupported(String ext) {
        return "txt".equals(ext) || "md".equals(ext);
    }

    private static String buildDocIdFromFilename(String filename) {
        String base = filename.replaceAll("\\.[^.]+$", "")
                .replaceAll("[^a-zA-Z0-9_-]", "-")
                .replaceAll("-+", "-")
                .toLowerCase(Locale.ROOT);
        if (base.isBlank()) {
            base = "upload-doc";
        }
        String suffix = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMddHHmmss"));
        return base + "-" + suffix;
    }

    public record UploadPayload(String docId, String filename, String content, long bytes) {
    }
}
