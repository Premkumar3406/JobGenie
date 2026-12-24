import api_client


def test_base_url_uses_url_from_streamlit_secrets(monkeypatch):
    monkeypatch.delenv("JOBGENIE_API_URL", raising=False)
    monkeypatch.delenv("JOBGENIE_API_HOST", raising=False)
    secrets = {"JOBGENIE_API_URL": "https://api.example.com/"}
    monkeypatch.setattr(
        api_client,
        "_secret_value",
        secrets.get,
    )

    assert api_client._base_url() == "https://api.example.com"


def test_environment_url_takes_precedence_over_streamlit_secrets(monkeypatch):
    monkeypatch.setenv("JOBGENIE_API_URL", "https://api.example.com/")
    monkeypatch.setattr(
        api_client,
        "_secret_value",
        lambda name: "https://ignored.example.com",
    )

    assert api_client._base_url() == "https://api.example.com"


def test_base_url_supports_api_host_secret(monkeypatch):
    monkeypatch.delenv("JOBGENIE_API_URL", raising=False)
    monkeypatch.delenv("JOBGENIE_API_HOST", raising=False)
    monkeypatch.setattr(
        api_client,
        "_secret_value",
        lambda name: "api.example.com" if name == "JOBGENIE_API_HOST" else None,
    )

    assert api_client._base_url() == "https://api.example.com"
