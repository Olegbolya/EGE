import base64

import pytest
from app import llm_gateway as gateway
from app.beta import validate_beta_settings
from app.config import settings


def test_beta_tutor_requires_release_budget_and_clean_question(monkeypatch):
    for key, value in dict(BETA_MODE=True, BETA_LOCAL_TEST=False, BETA_RELEASE_READY=True,
                           BETA_LLM_ENABLED=True, LLM_MODEL="test", LLM_API_KEY="test",
                           LLM_BASE_URL="https://llm.api.cloud.yandex.net/v1").items():
        monkeypatch.setattr(settings, key, value)
    sent = []
    monkeypatch.setattr(gateway, "_send_chat", lambda *args: sent.append(args) or "объяснение")

    def ask(message="Как построить график параболы?", reserve=lambda: True, **kwargs):
        return gateway.ask_mascot("math", message, reserve_beta_chat=reserve, **kwargs)

    ask(reserve=lambda: False)
    ask(external_ai_allowed=False)
    ask("Моя почта test@example.com, как построить параболу?")
    ask(has_image_or_document=True)
    ask(lite_mode=True)
    assert not sent
    assert ask()["reply"] == "объяснение"
    monkeypatch.setattr(settings, "BETA_LOCAL_TEST", True)
    ask()
    assert len(sent) == 1
    with pytest.raises(RuntimeError):
        validate_beta_settings()


def test_beta_ocr_only_internal(monkeypatch):
    monkeypatch.setattr(settings, "BETA_MODE", True)
    monkeypatch.setattr(settings, "BETA_LOCAL_TEST", False)
    data = b"\x89PNG\r\n\x1a\n" + b"synthetic-header-only"
    image = base64.b64encode(data).decode()
    urls = []

    def fake_post(self, url, **kwargs):
        urls.append(url)
        assert kwargs == {"content": data}
        return gateway.httpx.Response(200, request=gateway.httpx.Request("POST", url), json={"text": "129"})

    monkeypatch.setattr(gateway.httpx.Client, "post", fake_post)
    assert gateway.extract_text_from_image_b64(image) == ("129", "ocr-local")
    monkeypatch.setattr(settings, "BETA_LOCAL_TEST", True)
    assert gateway.extract_text_from_image_b64(image)[0] is None
    assert urls == ["http://tools:8001/ocr"]
