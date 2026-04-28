from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from persistence import (
    ChatMessageRow,
    DocumentRow,
    ENGINE,
    KnowledgeBaseRow,
    RagChunkRow,
    RagSessionRow,
    Session,
    init_persistence,
)


ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "sample_data" / "demo_kbs.json"


def split_text(content: str, chunk_size: int = 300) -> list[str]:
    """和主项目保持一致的简单切片策略。"""
    content = " ".join(content.split()).strip()
    if not content:
        return []
    return [content[i : i + chunk_size] for i in range(0, len(content), chunk_size)]


def reset_tables() -> None:
    """重灌演示数据前先清空旧表，保证结果可复现。"""
    with Session(ENGINE) as s:
        s.query(RagSessionRow).delete()
        s.query(RagChunkRow).delete()
        s.query(ChatMessageRow).delete()
        s.query(DocumentRow).delete()
        s.query(KnowledgeBaseRow).delete()
        s.commit()


def seed() -> None:
    """把 sample_data 中的知识库写入当前配置的数据库。"""
    init_persistence()
    reset_tables()

    payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    now = datetime.now()

    with Session(ENGINE) as s:
        for kb in payload["knowledge_bases"]:
            s.add(
                KnowledgeBaseRow(
                    name=kb["name"],
                    description=kb.get("description", ""),
                    created_at=now,
                )
            )
            for doc in kb["documents"]:
                doc_row = DocumentRow(
                    kb_name=kb["name"],
                    name=doc["name"],
                    content=doc["content"],
                    size_kb=len(doc["content"].encode("utf-8")) / 1024,
                    created_at=now,
                )
                s.add(doc_row)
                for piece in split_text(doc["content"]):
                    s.add(RagChunkRow(doc_id=f"{kb['name']}::{doc['name']}", text=piece, created_at=now))
        s.commit()


if __name__ == "__main__":
    seed()
    print("示例知识库数据已写入数据库。")
