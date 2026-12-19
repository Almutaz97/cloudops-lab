import pytest

from app.monitor_policy import validate_target_url


ALLOWED = {"http://127.0.0.1:9000"}


def test_allowed_destination():
    validate_target_url(
        "http://127.0.0.1:9000/health",
        ALLOWED,
    )


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:22",
    "http://169.254.169.254",
    "http://192.168.1.1",
    "http://example.com",
    "file:///etc/passwd",
    "http://user:pass@127.0.0.1:9000",
    "http://localhost:9000",
    "http://[::1]:9000",
])
def test_forbidden_destination(url):
    with pytest.raises(ValueError):
        validate_target_url(url, ALLOWED)


def test_metadata_always_blocked():
    with pytest.raises(ValueError):
        validate_target_url(
            "http://169.254.169.254",
            {"http://169.254.169.254:80"},
        )
