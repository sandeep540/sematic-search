from ui.app.config import Settings


def test_settings_read_openai_compatible_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "http://llm.test/v1")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    settings = Settings()

    assert settings.openai_api_key == "test-key"
    assert settings.openai_base_url == "http://llm.test/v1"
    assert settings.openai_model == "test-model"
    assert settings.openai_provider_base_url == "http://llm.test/v1"


def test_settings_normalize_chat_completions_url(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "https://integrate.api.nvidia.com/v1/chat/completions")
    settings = Settings()
    assert settings.openai_provider_base_url == "https://integrate.api.nvidia.com/v1"


def test_nvidia_generation_settings_have_fast_defaults():
    settings = Settings()
    assert settings.openai_max_tokens == 65536
    assert settings.nvidia_reasoning_budget == 8192
    assert settings.openai_temperature == 0.1
    assert settings.openai_top_p == 0.95


def test_gemini_provider_requires_gemini_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    settings = Settings()
    try:
        settings.validate_llm()
    except RuntimeError as exc:
        assert "GEMINI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing Gemini configuration to fail")


def test_settings_requires_api_key_and_model():
    settings = Settings(openai_api_key="", openai_model="")

    try:
        settings.validate_llm()
    except RuntimeError as exc:
        assert "OPENAI_API_KEY" in str(exc)
        assert "OPENAI_MODEL" in str(exc)
    else:
        raise AssertionError("Expected missing LLM configuration to fail")
