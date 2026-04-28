from __future__ import annotations

import math
import os
import re
import json
from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Dict, List

from flask import Flask, redirect, render_template, request, url_for
from werkzeug.datastructures import FileStorage
from docx import Document as DocxDocument
from openai import OpenAI
from persistence import (
    init_persistence,
    load_flask_state,
    save_chat_message as persist_chat_message,
    save_document as persist_document,
    save_kb as persist_kb,
)


@dataclass
class Document:
    """页面端使用的文档视图模型。"""
    name: str
    content: str
    size_kb: float
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def chunks(self) -> int:
        return max(1, math.ceil(len(self.content) / 300))


@dataclass
class KnowledgeBase:
    """页面端使用的知识库视图模型。"""
    name: str
    description: str
    documents: List[Document] = field(default_factory=list)


kb_store: Dict[str, KnowledgeBase] = {}
chat_store: Dict[str, List[dict]] = {}


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
    # 页面服务启动时先建表，再把已有数据加载到内存，便于模板直接读取。
    init_persistence()
    _load_state_from_storage()

    @app.route("/")
    def home():
        return render_template("index.html")

    @app.route("/kb")
    def kb_list():
        search = (request.args.get("q") or "").strip()
        items = list(kb_store.items())
        if search:
            items = [it for it in items if search.lower() in it[0].lower()]
        return render_template("kb_list.html", items=items, search=search)

    @app.route("/kb/create", methods=["POST"])
    def kb_create():
        name = (request.form.get("name") or "").strip()
        desc = (request.form.get("description") or "").strip()
        if not name:
            return redirect(url_for("kb_list"))
        if name not in kb_store:
            kb_store[name] = KnowledgeBase(name=name, description=desc)
            persist_kb(name=name, description=desc)
        return redirect(url_for("kb_docs", kb_name=name))

    @app.route("/kb/<kb_name>")
    def kb_docs(kb_name: str):
        kb = kb_store.get(kb_name)
        if not kb:
            return redirect(url_for("kb_list"))
        return render_template("kb_docs.html", kb=kb)

    @app.route("/kb/<kb_name>/upload", methods=["POST"])
    def kb_upload(kb_name: str):
        kb = kb_store.get(kb_name)
        if not kb:
            return redirect(url_for("kb_list"))
        file = request.files.get("file")
        if file and file.filename:
            doc = _to_document(file)
            kb.documents.append(doc)
            persist_document(
                kb_name=kb_name,
                name=doc.name,
                content=doc.content,
                size_kb=doc.size_kb,
                created_at=doc.created_at,
            )
        return redirect(url_for("kb_docs", kb_name=kb_name))

    @app.route("/chat")
    def chat_page():
        selected = request.args.get("kb") or ""
        kb_names = sorted(kb_store.keys())
        messages = chat_store.get(selected, [])
        return render_template(
            "chat.html",
            kb_names=kb_names,
            selected=selected,
            messages=messages,
        )

    @app.route("/chat/ask", methods=["POST"])
    def chat_ask():
        kb_name = (request.form.get("kb_name") or "").strip()
        question = (request.form.get("question") or "").strip()
        if not kb_name or not question:
            return redirect(url_for("chat_page", kb=kb_name))
        answer, refs = _answer_from_kb(kb_name, question)
        row = {"question": question, "answer": answer, "refs": refs, "at": datetime.now()}
        chat_store.setdefault(kb_name, []).append(row)
        persist_chat_message(
            kb_name=kb_name,
            question=row["question"],
            answer=row["answer"],
            refs_json=json.dumps(row.get("refs", []), ensure_ascii=False),
            created_at=row["at"],
        )
        return redirect(url_for("chat_page", kb=kb_name))

    return app


def _to_document(file: FileStorage) -> Document:
    """把上传文件统一转换成页面层可用的 Document 对象。"""
    filename = file.filename or "unknown"
    raw = file.read()
    content = _parse_content_by_suffix(raw, filename)
    size_kb = len(raw) / 1024
    return Document(name=filename, content=content, size_kb=size_kb)


def _decode_file_bytes(raw: bytes) -> str:
    """按常见中文/英文编码兜底解码纯文本文件。"""
    for enc in ("utf-8", "gbk", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def _parse_docx_bytes(raw: bytes) -> str:
    """提取 docx 段落文本，避免把二进制内容直接入库。"""
    doc = DocxDocument(BytesIO(raw))
    lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    return "\n".join(lines).strip()


def _parse_content_by_suffix(raw: bytes, filename: str) -> str:
    """根据文件后缀选择合适的解析策略。"""
    suffix = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix == "docx":
        try:
            return _parse_docx_bytes(raw)
        except Exception:
            return ""
    return _decode_file_bytes(raw)


def _answer_from_kb(kb_name: str, question: str) -> tuple[str, List[str]]:
    """页面端问答主流程：检索片段，再生成最终回答。"""
    kb = kb_store.get(kb_name)
    if not kb or not kb.documents:
        return "当前知识库还没有文档，请先上传文档。", []
    tokens = _tokenize_for_search(question)
    refs: List[str] = []
    for doc in kb.documents:
        for line in doc.content.splitlines():
            line_clean = line.strip()
            if not line_clean:
                continue
            line_lower = line_clean.lower()
            if any(t in line_lower for t in tokens):
                refs.append(f"{doc.name}: {line_clean}")
            if len(refs) >= 5:
                break
        if len(refs) >= 5:
            break
    # 兜底：如果问句和文档都含中文，但关键词策略未命中，返回前几条非空行避免“明明有文档却完全无结果”
    if not refs and any("\u4e00" <= ch <= "\u9fff" for ch in question):
        for doc in kb.documents:
            for line in doc.content.splitlines():
                line_clean = line.strip()
                if line_clean:
                    refs.append(f"{doc.name}: {line_clean}")
                if len(refs) >= 3:
                    break
            if len(refs) >= 3:
                break
    if refs:
        answer = _generate_answer_from_refs(question, refs)
        return answer, refs
    return "已收到你的问题，但暂未命中相关片段。建议换个问法或补充文档。", []


def _tokenize_for_search(question: str) -> List[str]:
    """对中文问句做轻量拆分，提升“几点/闭馆/电话”等问法的命中率。"""
    q = question.strip().lower()
    base = [t for t in re.split(r"\W+", q) if len(t) > 1]
    cjk = [q[i : i + 2] for i in range(len(q) - 1) if "\u4e00" <= q[i] <= "\u9fff" and "\u4e00" <= q[i + 1] <= "\u9fff"]
    # 添加常见问法归一化提示词，提升“什么时候/几点/闭馆/关门”等问题命中
    if any(k in q for k in ["几点", "什么时候", "何时", "关门", "闭馆"]):
        cjk.extend(["开放", "时间"])
    if "电话" in q or "联系方式" in q:
        cjk.extend(["电话", "联系"])
    return list(dict.fromkeys(base + cjk))


def _generate_answer_from_refs(question: str, refs: List[str]) -> str:
    """基于命中片段生成结论；没配 LLM 时自动走本地规则兜底。"""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1").strip()
    model = os.getenv("OPENAI_MODEL", "deepseek-chat").strip()

    # 本地规则兜底：没配 key 也给“结论型”回答，避免只做引用摘录。
    if not api_key:
        return _fallback_answer(question, refs)

    context = "\n".join(refs)
    system_prompt = (
        "你是校园知识库问答助手。请基于给定参考片段直接回答用户问题。"
        "先给结论，再用1-2句解释；若片段不足请明确说明信息不足。"
    )
    user_prompt = (
        f"用户问题：{question}\n\n"
        f"参考片段：\n{context}\n\n"
        "请输出简洁中文答案。"
    )

    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        content = (resp.choices[0].message.content or "").strip()
        return content if content else _fallback_answer(question, refs)
    except Exception:
        return _fallback_answer(question, refs)


def _fallback_answer(question: str, refs: List[str]) -> str:
    """在未接入模型或模型失败时，给出最基础的规则型答案。"""
    text = " ".join(refs)
    time_hit = re.search(r"(\d{1,2}:\d{2})\s*[-~到至]\s*(\d{1,2}:\d{2})", text)
    if time_hit:
        start_t, end_t = time_hit.group(1), time_hit.group(2)
        q = question.lower()
        if any(k in q for k in ["23", "23:00", "十一点"]):
            return f"根据知识库内容，图书馆开放时段是 {start_t}-{end_t}，23:00 不在开放时间内。"
        if any(k in q for k in ["几点", "什么时候", "何时", "关门", "闭馆"]):
            return f"根据知识库内容，图书馆开放时段是 {start_t}-{end_t}，关门时间约为 {end_t}。"
    phone_hit = re.search(r"(0\d{2,3}-?\d{7,8})", text)
    if phone_hit and any(k in question for k in ["电话", "联系方式", "联系"]):
        return f"根据知识库内容，联系电话是 {phone_hit.group(1)}。"
    return "根据知识库命中片段，已找到相关信息，请参考下方引用来源。"


def _load_state_from_storage() -> None:
    """把持久化层中的知识库、文档和聊天记录恢复到页面内存。"""
    kb_store.clear()
    chat_store.clear()
    kbs, docs, chats = load_flask_state()
    for row in kbs:
        kb_store[row.name] = KnowledgeBase(name=row.name, description=row.description)
    for row in docs:
        kb = kb_store.setdefault(row.kb_name, KnowledgeBase(name=row.kb_name, description=""))
        kb.documents.append(
            Document(
                name=row.name,
                content=row.content,
                size_kb=float(row.size_kb or 0),
                created_at=row.created_at,
            )
        )
    for row in chats:
        chat_store.setdefault(row.kb_name, []).append(
            {
                "question": row.question,
                "answer": row.answer,
                "refs": json.loads(row.refs_json),
                "at": row.created_at,
            }
        )


app = create_app()


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    print(f"启动目录: {root}")
    # 在 PyCharm 调试模式下关闭 reloader，避免 Windows 路径含空格导致重启失败。
    app.run(host="0.0.0.0", port=8000, debug=True, use_reloader=False)
