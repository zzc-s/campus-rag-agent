from __future__ import annotations

import os
import re
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from io import BytesIO
from typing import DefaultDict, Dict, List
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from docx import Document as DocxDocument
from pydantic import BaseModel, Field
from persistence import (
    clear_session_lines,
    init_persistence,
    load_rag_state,
    save_rag_chunk,
    save_session_line,
)

try:
    from openai import OpenAI
except Exception:  # pragma: no cover
    OpenAI = None


def now_iso() -> str:
    """统一生成 UTC 时间戳，便于错误体和健康检查输出。"""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def get_cfg_int(name: str, default: int) -> int:
    """从环境变量读取整数配置，读取失败时回退默认值。"""
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


RATE_LIMIT_PER_MIN = get_cfg_int("AGENT_RATE_LIMIT_MAX_REQUESTS_PER_MINUTE", 60)
UPLOAD_MAX_BYTES = get_cfg_int("AGENT_UPLOAD_MAX_BYTES", 5 * 1024 * 1024)
LLM_TIMEOUT_SECONDS = get_cfg_int("LLM_OPENAI_TIMEOUT_SECONDS", 120)
KB_MODE = os.getenv("KB_MODE", "in-memory")

LLM_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
LLM_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

LIMITED_PATHS = {
    "/api/agent/chat",
    "/api/agent/chat/session",
    "/api/agent/ask",
    "/api/agent/ask/session",
    "/api/agent/ingest",
    "/api/agent/upload",
}


@dataclass
class Chunk:
    """API 侧检索片段的内存表示。"""
    doc_id: str
    text: str


CHUNKS: List[Chunk] = []
SESSIONS: Dict[str, List[str]] = defaultdict(list)
RATE_COUNTERS: DefaultDict[str, deque[float]] = defaultdict(deque)


class ApiErrorResponse(BaseModel):
    """统一错误返回体。"""
    code: str
    message: str
    timestamp: str
    path: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)


class SessionChatRequest(BaseModel):
    sessionId: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)


class IngestRequest(BaseModel):
    docId: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    answer: str
    references: List[str]


def api_error(status: int, code: str, message: str, path: str) -> JSONResponse:
    """构造统一错误 JSON，避免前端处理多种异常格式。"""
    body = ApiErrorResponse(code=code, message=message, timestamp=now_iso(), path=path)
    return JSONResponse(status_code=status, content=body.model_dump())


def split_text(content: str, chunk_size: int = 300) -> List[str]:
    """按固定长度切片，先跑通最小 RAG 链路。"""
    normalized = re.sub(r"\s+", " ", content).strip()
    if not normalized:
        return []
    return [normalized[i : i + chunk_size] for i in range(0, len(normalized), chunk_size)]


def decode_text_bytes(raw: bytes) -> str:
    """按常见编码尝试解码上传的纯文本文件。"""
    for enc in ("utf-8", "gbk", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def parse_docx_bytes(raw: bytes) -> str:
    """读取 docx 段落文本，用于上传入库。"""
    doc = DocxDocument(BytesIO(raw))
    lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    return "\n".join(lines).strip()


def parse_upload_content(raw: bytes, suffix: str) -> str:
    """根据文件类型选择文本解析方式。"""
    if suffix == "docx":
        return parse_docx_bytes(raw)
    return decode_text_bytes(raw)


def tokenize_for_retrieve(q: str) -> List[str]:
    """对中文问题做轻量 token 化，提升中文问答召回率。"""
    base = [t for t in re.split(r"\W+", q.lower()) if len(t) > 1]
    cjk = [q[i : i + 2] for i in range(len(q) - 1) if "\u4e00" <= q[i] <= "\u9fff" and "\u4e00" <= q[i + 1] <= "\u9fff"]
    return list(dict.fromkeys(base + cjk))


def retrieve(question: str, top_k: int = 3) -> List[str]:
    """当前教学版检索：基于关键词重叠进行简单排序。"""
    tokens = tokenize_for_retrieve(question)
    scored = []
    for c in CHUNKS:
        line = c.text.lower()
        score = sum(1 for t in tokens if t and t in line)
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [f"{x.doc_id}: {x.text}" for _, x in scored[: max(1, top_k)]]


def session_context(session_id: str, turns: int = 6) -> str:
    """把最近几轮会话拼成上下文，供模型理解指代关系。"""
    history = SESSIONS.get(session_id, [])
    return "\n".join(history[-turns:])


def call_llm(question: str, refs: List[str], memory_context: str = "") -> str:
    """统一封装模型调用；未配置模型时回退到本地说明文本。"""
    api_key = os.getenv("OPENAI_API_KEY")
    context = "\n".join(refs) if refs else "无可用知识片段"
    system_prompt = (
        "你是校园知识库问答助手。优先基于参考片段回答；"
        "如果参考不足，明确说信息不足，不要编造。"
    )
    user_prompt = (
        f"历史对话:\n{memory_context if memory_context else '无'}\n\n"
        f"参考片段:\n{context}\n\n"
        f"用户问题: {question}"
    )

    if OpenAI is None or not api_key:
        return (
            "【本地回退答案】当前未配置可用 LLM（OPENAI_API_KEY 或 openai 包）。\n"
            f"问题：{question}\n命中片段数：{len(refs)}"
        )

    client = OpenAI(api_key=api_key, base_url=LLM_BASE_URL, timeout=LLM_TIMEOUT_SECONDS)
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.2,
    )
    return resp.choices[0].message.content or "模型未返回内容。"


def append_turn(session_id: str, q: str, a: str) -> None:
    """内存与持久化双写会话记录。"""
    SESSIONS[session_id].append(f"Q: {q}")
    SESSIONS[session_id].append(f"A: {a}")
    SESSIONS[session_id] = SESSIONS[session_id][-20:]
    save_session_line(session_id, f"Q: {q}", datetime.now())
    save_session_line(session_id, f"A: {a}", datetime.now())


app = FastAPI(title="Campus RAG Agent API", version="0.2.0")


@app.on_event("startup")
def load_persistent_state() -> None:
    """服务启动时，把数据库中的片段和会话恢复到内存。"""
    init_persistence()
    CHUNKS.clear()
    SESSIONS.clear()
    chunks, session_lines = load_rag_state()
    for row in chunks:
        CHUNKS.append(Chunk(doc_id=row.doc_id, text=row.text))
    for row in session_lines:
        SESSIONS[row.session_id].append(row.line)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    """对核心写接口和问答接口做简单按 IP 限流。"""
    if request.url.path not in LIMITED_PATHS:
        return await call_next(request)

    ip = request.client.host if request.client else "unknown"
    now_ts = time.time()
    win_start = now_ts - 60
    q = RATE_COUNTERS[ip]
    while q and q[0] < win_start:
        q.popleft()
    if len(q) >= RATE_LIMIT_PER_MIN:
        return api_error(429, "RATE_LIMIT", "请求过于频繁，请稍后再试", request.url.path)
    q.append(now_ts)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """把 Pydantic 校验异常转成统一错误体。"""
    msg = "请求参数不合法"
    if exc.errors():
        first = exc.errors()[0]
        field = ".".join(str(x) for x in first.get("loc", [])[1:])
        detail = first.get("msg", "invalid value")
        msg = f"{field} {detail}" if field else detail
    return api_error(400, "VALIDATION_ERROR", msg, request.url.path)


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    code = "HTTP_ERROR"
    if exc.status_code == 429:
        code = "RATE_LIMIT"
    elif exc.status_code == 400:
        code = "VALIDATION_ERROR"
    return api_error(exc.status_code, code, str(exc.detail), request.url.path)


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    """兜底异常处理，避免直接暴露默认 HTML 错误页。"""
    return api_error(500, "INTERNAL_ERROR", str(exc), request.url.path)


@app.get("/api/agent/health")
def health() -> dict:
    docs = len({c.doc_id for c in CHUNKS})
    return {
        "status": "ok",
        "documents": docs,
        "chunks": len(CHUNKS),
        "kbMode": KB_MODE,
        "llmBaseUrl": LLM_BASE_URL,
        "llmModel": LLM_MODEL,
        "timeoutSeconds": LLM_TIMEOUT_SECONDS,
        "time": now_iso(),
    }


@app.post("/api/agent/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    answer = call_llm(req.question, refs=[])
    return ChatResponse(answer=answer, references=[])


@app.post("/api/agent/chat/session", response_model=ChatResponse)
def chat_session(req: SessionChatRequest) -> ChatResponse:
    mem = session_context(req.sessionId)
    answer = call_llm(req.question, refs=[], memory_context=mem)
    append_turn(req.sessionId, req.question, answer)
    return ChatResponse(answer=answer, references=[])


@app.post("/api/agent/ingest")
def ingest(req: IngestRequest) -> dict:
    pieces = split_text(req.content)
    if not pieces:
        raise HTTPException(status_code=400, detail="content 不能为空")
    for p in pieces:
        CHUNKS.append(Chunk(doc_id=req.docId, text=p))
        save_rag_chunk(req.docId, p, datetime.now())
    return {"docId": req.docId, "chunks": len(pieces)}


@app.post("/api/agent/upload")
async def upload(file: UploadFile = File(...), docId: str | None = None) -> dict:
    if not file.filename:
        raise HTTPException(status_code=400, detail="file 不能为空")
    suffix = (file.filename.rsplit(".", 1)[-1] if "." in file.filename else "").lower()
    if suffix not in {"txt", "md", "docx"}:
        raise HTTPException(status_code=400, detail="仅支持 txt / md / docx 文件")

    raw = await file.read()
    if len(raw) > UPLOAD_MAX_BYTES:
        raise HTTPException(status_code=400, detail=f"文件大小超过限制: {UPLOAD_MAX_BYTES} bytes")
    content = parse_upload_content(raw, suffix)

    auto_doc_id = docId.strip() if docId and docId.strip() else f"{file.filename}-{uuid4().hex[:8]}"
    pieces = split_text(content)
    if not pieces:
        raise HTTPException(status_code=400, detail="文件内容为空")
    for p in pieces:
        CHUNKS.append(Chunk(doc_id=auto_doc_id, text=p))
        save_rag_chunk(auto_doc_id, p, datetime.now())
    return {"docId": auto_doc_id, "chunks": len(pieces), "filename": file.filename, "bytes": len(raw)}


@app.post("/api/agent/ask", response_model=ChatResponse)
def ask(req: ChatRequest) -> ChatResponse:
    refs = retrieve(req.question, top_k=3)
    answer = call_llm(req.question, refs=refs)
    return ChatResponse(answer=answer, references=refs)


@app.post("/api/agent/ask/session", response_model=ChatResponse)
def ask_session(req: SessionChatRequest) -> ChatResponse:
    refs = retrieve(req.question, top_k=3)
    mem = session_context(req.sessionId)
    answer = call_llm(req.question, refs=refs, memory_context=mem)
    append_turn(req.sessionId, req.question, answer)
    return ChatResponse(answer=answer, references=refs)


@app.get("/api/agent/session/{session_id}")
def get_session(session_id: str) -> dict:
    return {"sessionId": session_id, "history": SESSIONS.get(session_id, [])}


@app.post("/api/agent/session/clear")
def clear_session(sessionId: str) -> dict:
    SESSIONS.pop(sessionId, None)
    clear_session_lines(sessionId)
    return {"sessionId": sessionId, "cleared": True}
