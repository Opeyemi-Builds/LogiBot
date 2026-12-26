import hmac

from fastapi import Header, Query, HTTPException, status

from core.config import API_KEY


def require_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    api_key: str | None = Query(default=None),
) -> None:
    """Dependency for HTTP routes. No-op unless LOGIBOT_API_KEY is configured."""
    if not API_KEY:
        return
    supplied = x_api_key or api_key or ""
    if not hmac.compare_digest(supplied, API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
        )


def check_ws_api_key(api_key: str | None) -> bool:
    """Validate api_key for WebSocket connections (query string)."""
    if not API_KEY:
        return True
    return hmac.compare_digest(api_key or "", API_KEY)
