import json
import httpx
from PIL import Image

from app.core.config import settings
from app.services.ai_analysis import AIAnalysisError, OpenRouterAIService
from cli.main import main


def create_png(tmp_path, name="suspicious.png"):
    path = tmp_path / name
    Image.new("RGB", (40, 40), color=(120, 140, 160)).save(path, format="PNG")
    return path


def mock_response(status=200, content=None):
    if content is None:
        content = {
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "risk_level": "Medium",
                        "confirmed_findings": [],
                        "potential_indicators": ["An anomalous metadata field was reported."],
                        "inconclusive_results": ["No confirmed hidden payload evidence."],
                        "recommendations": ["Compare with the original image."],
                    })
                }
            }]
        }
    return httpx.Response(status, json=content)


def test_successful_ai_analysis_without_forensics():
    transport = httpx.MockTransport(lambda request: mock_response())
    service = OpenRouterAIService("test-secret", "test/model", transport=transport)
    result = service.analyze({"format": "PNG", "width": 40, "height": 40}, None)
    assert result["risk_level"] == "Medium"
    assert result["potential_indicators"]


def test_missing_api_key():
    service = OpenRouterAIService(None, "test/model")
    try:
        service.analyze({"format": "PNG"}, None)
        assert False, "Expected missing key error"
    except AIAnalysisError as exc:
        assert exc.code == "missing_api_key"


def test_invalid_api_key():
    transport = httpx.MockTransport(lambda request: mock_response(401))
    service = OpenRouterAIService("bad-key", "test/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "invalid_api_key"


def test_provider_timeout():
    def timeout(request):
        raise httpx.ReadTimeout("timed out")

    service = OpenRouterAIService("test-key", "test/model", transport=httpx.MockTransport(timeout))
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "provider_timeout"


def test_network_failure():
    def failure(request):
        raise httpx.ConnectError("network down")

    service = OpenRouterAIService("test-key", "test/model", transport=httpx.MockTransport(failure))
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "network_error"


def test_rate_limit_response():
    transport = httpx.MockTransport(lambda request: mock_response(429))
    service = OpenRouterAIService("test-key", "test/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "rate_limit"


def test_unsupported_model_response():
    transport = httpx.MockTransport(lambda request: mock_response(404))
    service = OpenRouterAIService("test-key", "unsupported/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "unsupported_model"


def test_provider_unavailable_response():
    transport = httpx.MockTransport(lambda request: mock_response(503))
    service = OpenRouterAIService("test-key", "test/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "provider_unavailable"


def test_invalid_ai_response():
    transport = httpx.MockTransport(
        lambda request: mock_response(200, {"choices": [{"message": {"content": "not json"}}]})
    )
    service = OpenRouterAIService("test-key", "test/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False
    except AIAnalysisError as exc:
        assert exc.code == "invalid_ai_response"


def test_empty_forensic_findings_are_sent_as_inconclusive(tmp_path):
    prompts = []

    def handler(request):
        prompts.append(json.loads(request.content)["messages"][1]["content"])
        return mock_response()

    transport = httpx.MockTransport(handler)
    service = OpenRouterAIService("test-key", "test/model", transport=transport)
    result = service.analyze({"format": "PNG"}, {})
    assert result["risk_level"] == "Medium"
    assert '"forensic_analysis": {}' in prompts[0]


def test_missing_forensic_data_is_explicitly_a_limitation():
    service = OpenRouterAIService("test-key", "test/model")
    prompt = service._build_prompt({"format": "PNG"}, None)
    assert '"forensic_analysis": null' in prompt
    assert "forensic tools were not run" in prompt


def test_invalid_ai_response_shape_is_reported():
    transport = httpx.MockTransport(
        lambda request: mock_response(200, {"choices": [{"message": {"content": "[]"}}]})
    )
    service = OpenRouterAIService("test-key", "test/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False, "Expected invalid response error"
    except AIAnalysisError as exc:
        assert exc.code == "invalid_ai_response"


def test_ai_response_requires_all_expected_fields():
    transport = httpx.MockTransport(
        lambda request: mock_response(
            200,
            {
                "choices": [{
                    "message": {
                        "content": json.dumps({"risk_level": "Unknown"})
                    }
                }]
            },
        )
    )
    service = OpenRouterAIService("test-key", "test/model", transport=transport)
    try:
        service.analyze({}, None)
        assert False, "Expected invalid response error"
    except AIAnalysisError as exc:
        assert exc.code == "invalid_ai_response"


def test_ai_response_redacts_api_key_from_findings():
    api_key = "private-test-key"
    response = {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "risk_level": "Low",
                    "confirmed_findings": [api_key],
                    "potential_indicators": [],
                    "inconclusive_results": [],
                    "recommendations": [],
                })
            }
        }]
    }
    service = OpenRouterAIService(
        api_key,
        "test/model",
        transport=httpx.MockTransport(lambda request: mock_response(200, response)),
    )
    result = service.analyze({}, None)
    assert result["confirmed_findings"] == ["[REDACTED]"]


def test_unsupported_hidden_data_claim_is_not_reported_as_confirmed():
    response = {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "risk_level": "High",
                    "confirmed_findings": ["Hidden payload exists in the image."],
                    "potential_indicators": [],
                    "inconclusive_results": [],
                    "recommendations": [],
                })
            }
        }]
    }
    service = OpenRouterAIService(
        "test-key",
        "test/model",
        transport=httpx.MockTransport(lambda request: mock_response(200, response)),
    )
    result = service.analyze({}, None)
    assert result["confirmed_findings"] == []
    assert any("not treated as confirmed" in item for item in result["inconclusive_results"])


def test_prompt_context_is_bounded_and_remains_valid_json():
    service = OpenRouterAIService("test-key", "test/model")
    prompt = service._build_prompt({"metadata": "x" * 100_000}, None)
    context = prompt.split("\n\n", 1)[1].split("\n\nReturn this exact JSON shape:", 1)[0]
    assert len(context) <= 24_000
    assert "truncated" in context
    assert isinstance(json.loads(context), dict)


def test_cli_json_output_is_valid_and_does_not_leak_key(tmp_path, monkeypatch, capsys):
    image = create_png(tmp_path)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "super-secret-key")

    transport = httpx.MockTransport(lambda request: mock_response())

    def mock_init(self, api_key, model, base_url, timeout_seconds=60.0, transport=transport):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.transport = transport
        self.provider = "openrouter"

    monkeypatch.setattr(OpenRouterAIService, "__init__", mock_init)

    assert main(["ai", "analyze", str(image), "--json"]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["execution_status"] == "success"
    assert data["provider"] == "openrouter"
    assert any("Forensic tools were not run" in item for item in data["inconclusive_results"])
    assert "super-secret-key" not in captured.out
    assert "super-secret-key" not in captured.err


def test_cli_missing_api_key_reports_json_error_without_stdout(tmp_path, monkeypatch, capsys):
    image = create_png(tmp_path)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", None)

    assert main(["ai", "analyze", str(image), "--json"]) == 2
    captured = capsys.readouterr()
    error = json.loads(captured.err)
    assert "API key is missing" in error["error"]
    assert captured.out == ""


def test_ai_analysis_with_forensic_results(monkeypatch, tmp_path, capsys):
    image = create_png(tmp_path)
    seen = {}

    def fake_analyze(self, metadata, findings):
        assert self.model
        assert metadata["filename"] == image.name
        seen["findings"] = findings
        return {
            "risk_level": "Medium",
            "confirmed_findings": [],
            "potential_indicators": ["zsteg reported a suspicious channel."],
            "inconclusive_results": [],
            "recommendations": ["Investigate the channel."],
        }

    class FakeForensicOrchestrator:
        def analyze_carrier(self, *, file_bytes, filename):
            assert file_bytes
            assert filename == image.name
            return {
                "tool_availability": {"exiftool": True, "zsteg": True, "steghide": False},
                "risk_assessment": {"risk_level": "Medium", "indicator_count": 1},
                "exiftool": {
                    "status": "success",
                    "tag_count": 10,
                    "suspicious_indicators": [{
                        "type": "Encoded comment",
                        "severity": "medium",
                        "detail": "private-exif-payload",
                    }],
                },
                "zsteg": {
                    "status": "success",
                    "findings": [{
                        "channel": "b1,rgb,lsb",
                        "detail": "text: private-zsteg-payload",
                    }],
                    "suspicious_indicators": [],
                },
                "steghide": {
                    "status": "unsupported_format",
                    "embedded_data_detected": False,
                    "suspicious_indicators": [],
                },
            }

    monkeypatch.setattr(OpenRouterAIService, "analyze", fake_analyze)
    monkeypatch.setattr("app.services.analysis.ForensicOrchestrator", FakeForensicOrchestrator)
    monkeypatch.setattr(settings, "OPENROUTER_API_KEY", "test-key")
    assert main(["ai", "analyze", str(image), "--include-forensics"]) == 0
    captured = capsys.readouterr()

    findings = seen["findings"]
    assert findings["tool_availability"]["exiftool"] is True
    assert findings["zsteg"]["findings"] == [{"channel": "b1,rgb,lsb"}]
    assert "private-exif-payload" not in json.dumps(findings)
    assert "private-zsteg-payload" not in json.dumps(findings)
    assert "Forensic checks were unavailable or unsupported for: steghide." in captured.out
    assert "[+] Forensic findings collected" in captured.err
    assert "AI ANALYSIS" in captured.out
