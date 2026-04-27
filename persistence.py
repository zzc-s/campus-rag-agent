from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

from sqlalchemy import DateTime, Float, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class KnowledgeBaseRow(Base):
    __tablename__ = "knowledge_bases"
    name: Mapped[str] = mapped_column(String(255), primary_key=True)
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class DocumentRow(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kb_name: Mapped[str] = mapped_column(String(255), index=True)
    name: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    size_kb: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ChatMessageRow(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    kb_name: Mapped[str] = mapped_column(String(255), index=True)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    refs_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class RagChunkRow(Base):
    __tablename__ = "rag_chunks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doc_id: Mapped[str] = mapped_column(String(255), index=True)
    text: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class RagSessionRow(Base):
    __tablename__ = "rag_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(255), index=True)
    line: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


def _database_url() -> str:
    raw = os.getenv("DATABASE_URL", "").strip()
    if raw:
        if raw.startswith("mysql://"):
            raw = "mysql+pymysql://" + raw[len("mysql://") :]
        return raw
    db_path = Path(__file__).resolve().parent / "data" / "app.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{db_path.as_posix()}"


ENGINE = create_engine(_database_url(), pool_pre_ping=True)


def init_persistence() -> None:
    Base.metadata.create_all(ENGINE)


def load_flask_state() -> tuple[list[KnowledgeBaseRow], list[DocumentRow], list[ChatMessageRow]]:
    with Session(ENGINE) as s:
        kbs = list(s.scalars(select(KnowledgeBaseRow).order_by(KnowledgeBaseRow.name)))
        docs = list(s.scalars(select(DocumentRow).order_by(DocumentRow.id)))
        chats = list(s.scalars(select(ChatMessageRow).order_by(ChatMessageRow.id)))
    return kbs, docs, chats


def save_kb(name: str, description: str) -> None:
    with Session(ENGINE) as s:
        row = s.get(KnowledgeBaseRow, name)
        if row is None:
            s.add(KnowledgeBaseRow(name=name, description=description))
        else:
            row.description = description
        s.commit()


def save_document(kb_name: str, name: str, content: str, size_kb: float, created_at: datetime) -> None:
    with Session(ENGINE) as s:
        s.add(
            DocumentRow(
                kb_name=kb_name,
                name=name,
                content=content,
                size_kb=size_kb,
                created_at=created_at,
            )
        )
        s.commit()


def save_chat_message(kb_name: str, question: str, answer: str, refs_json: str, created_at: datetime) -> None:
    with Session(ENGINE) as s:
        s.add(
            ChatMessageRow(
                kb_name=kb_name,
                question=question,
                answer=answer,
                refs_json=refs_json,
                created_at=created_at,
            )
        )
        s.commit()


def load_rag_state() -> tuple[list[RagChunkRow], list[RagSessionRow]]:
    with Session(ENGINE) as s:
        chunks = list(s.scalars(select(RagChunkRow).order_by(RagChunkRow.id)))
        sessions = list(s.scalars(select(RagSessionRow).order_by(RagSessionRow.id)))
    return chunks, sessions


def save_rag_chunk(doc_id: str, text: str, created_at: datetime) -> None:
    with Session(ENGINE) as s:
        s.add(RagChunkRow(doc_id=doc_id, text=text, created_at=created_at))
        s.commit()


def save_session_line(session_id: str, line: str, created_at: datetime) -> None:
    with Session(ENGINE) as s:
        s.add(RagSessionRow(session_id=session_id, line=line, created_at=created_at))
        s.commit()


def clear_session_lines(session_id: str) -> None:
    with Session(ENGINE) as s:
        rows = list(s.scalars(select(RagSessionRow).where(RagSessionRow.session_id == session_id)))
        for row in rows:
            s.delete(row)
        s.commit()
