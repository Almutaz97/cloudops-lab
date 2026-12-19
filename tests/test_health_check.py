import httpx
import pytest

from app.health_check import check_target


ALLOWED = frozenset({"http://127.0.0.1:9000"})
URL = "http://127.0.0.1:9000/health"


@pytest.mark.parametrize("status, healthy", [
    (200, True),
    (204, True),
    (301, False),
    (404, False),
    (503, False),
])
def test_http_status(monkeypatch, status, healthy):
    original_client = httpx.Client

    def handler(request):
        assert str(request.url) == URL

        return httpx.Response(
            status,
            headers={
                "Location": "http://169.254.169.254"
            },
        )

    def mock_client(**kwargs):
        assert kwargs["follow_redirects"] is False
        assert kwargs["trust_env"] is False

        return original_client(
            transport=httpx.MockTransport(handler),
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_target(URL, ALLOWED, 3)

    assert result.healthy is healthy
    assert result.http_status == status
    assert result.response_ms >= 0


def test_connection_failure(monkeypatch):
    original_client = httpx.Client

    def handler(request):
        raise httpx.ConnectError("Connection refused")

    def mock_client(**kwargs):
        return original_client(
            transport=httpx.MockTransport(handler),
            **kwargs,
        )

    monkeypatch.setattr(httpx, "Client", mock_client)

    result = check_target(URL, ALLOWED, 3)

    assert result.healthy is False
    assert result.http_status is None
    assert result.error == "ConnectError"


def test_blocked_destination(monkeypatch):
    def forbidden_client(**kwargs):
        pytest.fail("HTTP client must not be created")

    monkeypatch.setattr(httpx, "Client", forbidden_client)

    with pytest.raises(ValueError):
        check_target(
            "http://169.254.169.254",
            ALLOWED,
            3,
        )
