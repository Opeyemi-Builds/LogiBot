"""Shared Google service builder.

A single, cached service per API name. Token refresh is guarded by a lock so
two concurrent requests don't both try to refresh/write token.json.

Important: refresh with the scopes **stored in the token**, not with the
current GOOGLE_SCOPES list — Google rejects a refresh request for scopes the
token was never issued for (`invalid_scope`). If the stored token is missing
newer scopes, the user re-runs the OAuth flow once and the token is upgraded.
"""
import threading
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from core.config import (
    GOOGLE_CREDENTIALS_PATH,
    GOOGLE_TOKEN_PATH,
    GOOGLE_SCOPES,
)

_lock = threading.Lock()
_services: dict[str, object] = {}


def _token_scopes(creds: Credentials) -> list[str]:
    """Scopes actually granted to this token (what refresh must ask for)."""
    return list(creds.scopes or [])


def _load_credentials() -> Credentials:
    token_file = Path(GOOGLE_TOKEN_PATH)
    creds = None
    if token_file.exists():
        try:
            creds = Credentials.from_authorized_user_file(
                str(token_file), scopes=None
            )
        except Exception:
            creds = None

    if creds and creds.valid:
        return creds

    with _lock:
        # Re-read inside the lock: another thread may have refreshed already.
        if token_file.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(token_file), scopes=None)
            except Exception:
                creds = None
        if creds and creds.valid:
            return creds

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except RefreshError:
                # Stored token can't refresh (e.g. scope mismatch or revoked):
                # fall through to a fresh OAuth flow.
                creds = None
        else:
            creds = None

        if creds is None:
            if not Path(GOOGLE_CREDENTIALS_PATH).exists():
                raise FileNotFoundError(
                    "Missing credentials.json and valid token.json for Google APIs. "
                    "Re-run the Google OAuth flow once."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                GOOGLE_CREDENTIALS_PATH, GOOGLE_SCOPES
            )
            creds = flow.run_local_server(port=0)

        token_file.write_text(creds.to_json(), encoding="utf-8")
        return creds


def get_google_service(api_name: str, api_version: str):
    """Return a cached Google API client (e.g. 'calendar', 'v3')."""
    cached = _services.get(api_name)
    if cached is not None:
        return cached
    creds = _load_credentials()
    service = build(api_name, api_version, credentials=creds, cache_discovery=False)
    _services[api_name] = service
    return service


def reset_google_services() -> None:
    """Drop cached clients (e.g. after re-authentication)."""
    _services.clear()
