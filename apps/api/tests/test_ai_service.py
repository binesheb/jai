from __future__ import annotations

import pytest

import ai_service


def test_chunk_text_splits_long_content_with_overlap():
    text = " ".join(f"word{i}" for i in range(600))
    chunks = ai_service.chunk_text(text, max_chars=300, overlap=40)
    assert len(chunks) > 2
    assert all(len(chunk) <= 300 for chunk in chunks)
    assert chunks[0].split()[-1] in chunks[1].split()


def test_chunk_text_handles_empty_content():
    assert ai_service.chunk_text("   \n  ") == []


def test_embed_texts_validates_embedding_dimensions(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "_ollama_request",
        lambda *_args, **_kwargs: {"embeddings": [[0.1] * ai_service.VECTOR_DIMENSIONS]},
    )
    result = ai_service.embed_texts(["test text"])
    assert len(result) == 1
    assert len(result[0]) == 768


def test_embed_texts_rejects_wrong_vector_dimension(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "_ollama_request",
        lambda *_args, **_kwargs: {"embeddings": [[0.1, 0.2]]},
    )
    with pytest.raises(ai_service.AIServiceError, match="dimension mismatch"):
        ai_service.embed_texts(["test text"])


def test_runtime_status_reports_configured_models(monkeypatch):
    monkeypatch.setattr(ai_service, "CHAT_MODEL", "qwen3:8b")
    monkeypatch.setattr(
        ai_service,
        "_ollama_request",
        lambda *_args, **_kwargs: {
            "models": [{"name": "qwen3:8b"}, {"name": "embeddinggemma:latest"}]
        },
    )
    status = ai_service.get_runtime_status()
    assert status["runtime_available"] is True
    assert status["chat_model_available"] is True
    assert status["embedding_model_available"] is True


def test_runtime_status_degrades_cleanly_when_ollama_is_offline(monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise ai_service.AIServiceError("runtime offline")

    monkeypatch.setattr(ai_service, "_ollama_request", unavailable)
    status = ai_service.get_runtime_status()
    assert status["runtime_available"] is False
    assert status["available_models"] == []
    assert status["message"] == "runtime offline"


def test_chat_requires_explicit_hardware_selected_model(monkeypatch):
    monkeypatch.setattr(ai_service, "CHAT_MODEL", "")
    with pytest.raises(ai_service.AIServiceError, match="No local chat model is configured"):
        ai_service.run_chat(None, None, None, "Summarize sales")


def test_ai_tools_are_a_fixed_read_only_allowlist():
    names = {tool["function"]["name"] for tool in ai_service.AI_TOOLS}
    assert names == {
        "get_sales_summary",
        "get_location_sales",
        "get_customer_loyalty",
        "get_top_products",
    }
    assert all(tool["type"] == "function" for tool in ai_service.AI_TOOLS)


def test_prepare_document_generates_chunks_and_hash(monkeypatch):
    monkeypatch.setattr(
        ai_service,
        "embed_texts",
        lambda texts: [[0.01] * ai_service.VECTOR_DIMENSIONS for _ in texts],
    )
    prepared = ai_service.prepare_document("This is a valid knowledge document. " * 30)
    assert len(prepared["chunks"]) > 0
    assert len(prepared["vectors"]) == len(prepared["chunks"])
    assert len(prepared["content_hash"]) == 64


def test_prepare_document_rejects_empty_or_short_content():
    with pytest.raises(ai_service.AIServiceError, match="at least 20 characters"):
        ai_service.prepare_document("too short")


from uuid import uuid4


class FakeCursor:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self):
        self.statements = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, sql, params=None):
        self.statements.append((sql, params))
        if "FROM sales" in sql and "count(*)" in sql:
            return FakeCursor((2, 1250, 625, None, None))
        return FakeCursor()


def test_run_chat_executes_only_authorized_read_tool(monkeypatch):
    monkeypatch.setattr(ai_service, "CHAT_MODEL", "qwen3:8b")
    monkeypatch.setattr(
        ai_service,
        "get_runtime_status",
        lambda: {"runtime_available": True, "chat_model_available": True},
    )
    monkeypatch.setattr(ai_service, "search_knowledge", lambda *_args, **_kwargs: [])
    responses = [
        {
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {"function": {"name": "get_sales_summary", "arguments": {}}}
                ],
            }
        },
        {"message": {"role": "assistant", "content": "Your net sales are INR 1,250."}},
    ]
    monkeypatch.setattr(ai_service, "_ollama_request", lambda *_args, **_kwargs: responses.pop(0))
    connection = FakeConnection()
    result = ai_service.run_chat(
        lambda: connection,
        uuid4(),
        uuid4(),
        "What are our sales?",
    )
    assert result["answer"] == "Your net sales are INR 1,250."
    assert result["tools_used"] == ["get_sales_summary"]
    assert any("ai.tool.call" in sql for sql, _ in connection.statements)
    assert any("ai.chat" in sql for sql, _ in connection.statements)
