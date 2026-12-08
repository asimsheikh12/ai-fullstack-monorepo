def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_chat(client):
    res = client.post("/api/v1/chat", json={"message": "hi", "thread_id": "t1"})
    assert res.status_code == 200
    assert res.json() == {"thread_id": "t1", "answer": "hello from the fake model"}


def test_chat_stream(client):
    with client.stream("POST", "/api/v1/chat/stream", json={"message": "hi"}) as res:
        body = "".join(res.iter_text())
    assert "event: token" in body
    assert "event: done" in body


def test_chat_rejects_empty_message(client):
    assert client.post("/api/v1/chat", json={"message": ""}).status_code == 422


def test_openapi_documents_the_event_stream(client):
    spec = client.get("/openapi.json").json()
    stream = spec["paths"]["/api/v1/chat/stream"]["post"]["responses"]["200"]["content"]
    assert list(stream) == ["text/event-stream"]
    for name in ("TokenEvent", "ToolEvent", "DoneEvent", "ErrorEvent"):
        assert name in spec["components"]["schemas"]


def test_docs_can_be_disabled(monkeypatch):
    from fastapi.testclient import TestClient

    from app import main
    from core.config import Settings

    monkeypatch.setattr(main, "get_settings", lambda: Settings(_env_file=None, enable_docs=False))
    c = TestClient(main.create_app())
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert c.get(path).status_code == 404


def test_settings_export_dotenv_for_provider_sdks(tmp_path, monkeypatch):
    """Provider SDKs read keys like GROQ_API_KEY from os.environ, so .env must reach it."""
    import os

    from core.config import get_settings

    (tmp_path / ".env").write_text("E2E_FAKE_PROVIDER_KEY=from-dotenv\nCHAT_MODEL=x:y\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("E2E_FAKE_PROVIDER_KEY", raising=False)
    monkeypatch.setenv("CHAT_MODEL", "from-shell:wins")
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert os.environ["E2E_FAKE_PROVIDER_KEY"] == "from-dotenv"
        assert settings.chat_model == "from-shell:wins"
    finally:
        monkeypatch.delenv("E2E_FAKE_PROVIDER_KEY", raising=False)
        get_settings.cache_clear()


def test_stream_error_hides_internal_details(client):
    class BrokenGraph:
        async def astream(self, *args, **kwargs):
            raise RuntimeError("connection to db.internal:5432 refused")
            yield  # makes this an async generator

    client.app.state.graph = BrokenGraph()
    with client.stream("POST", "/api/v1/chat/stream", json={"message": "hi"}) as res:
        body = "".join(res.iter_text())
    assert "event: error" in body
    assert "db.internal" not in body
