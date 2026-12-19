from ipaddress import IPv4Address
from urllib.parse import urlsplit


def validate_target_url(
    url: str,
    allowed_origins: set[str],
) -> None:

    if not url.isascii() or any(
        ord(char) <= 32 or ord(char) == 127 for char in url
    ) or "\\" in url:
        raise ValueError("Invalid monitoring URL")

    parts = urlsplit(url)

    if parts.scheme not in {"http", "https"}:
        raise ValueError("Unsupported URL scheme")

    if parts.username is not None or parts.password is not None:
        raise ValueError("URL credentials are forbidden")

    if parts.fragment:
        raise ValueError("URL fragments are forbidden")

    try:
        address = IPv4Address(parts.hostname or "")
        port = parts.port
    except ValueError:
        raise ValueError("Invalid monitoring destination") from None

    if port is None:
        port = 443 if parts.scheme == "https" else 80

    if port == 0:
        raise ValueError("Invalid port")

    if parts.netloc not in {str(address), f"{address}:{port}"}:
        raise ValueError("Invalid URL authority")

    if (
        address.is_link_local
        or address.is_unspecified
        or address.is_multicast
        or address.is_reserved
    ):
        raise ValueError("Forbidden IP address")

    origin = f"{parts.scheme}://{address}:{port}"

    if origin not in allowed_origins:
        raise ValueError("Destination is not allowed")
