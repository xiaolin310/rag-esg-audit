from services.generation_service import GenerationService


def test_generate_returns_normalized_audit(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    service = GenerationService()
    captured = {}

    def fake_openai(model_name, query, context, api_key=None, prompt=None):
        captured["prompt"] = prompt
        return (
            '{"sufficient": true, "conclusion": "已披露", '
            '"evidence": "Scope 1 emissions were 12 kt.", '
            '"citations": [{"page": 4, "source": "report.pdf"}]}'
        )

    monkeypatch.setattr(service, "_generate_with_openai", fake_openai)
    result = service.generate(
        provider="openai",
        model_name="gpt-4",
        query="Describe Scope 1 emissions",
        search_results=[{
            "text": "Scope 1 emissions were 12 kt.",
            "score": 0.8,
            "metadata": {"page": "4", "source": "report.pdf"},
        }],
    )
    assert "披露要求：Describe Scope 1 emissions" in captured["prompt"]
    assert result["audit"]["sufficient"] is True
    assert result["audit"]["citations"] == [{"page": 4, "source": "report.pdf"}]
    assert (tmp_path / result["saved_filepath"]).exists()
