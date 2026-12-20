"""Interactive Google desktop authorization and a single, send-only Gmail POST."""

import base64
import json
import os
import re
from email.message import EmailMessage
from email.policy import SMTP
from pathlib import Path
from uuid import uuid4

import httpx
import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from .approval import Snapshot, address, self_address
from .ledger import Ledger

SCOPE = "https://www.googleapis.com/auth/gmail.send"
TOKEN = "https://oauth2.googleapis.com/token"
SEND = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"


class TokenTransport(requests.adapters.HTTPAdapter):
    """Constrain both desktop code exchange and token refresh, separate from Gmail POST."""

    def send(self, request, **kwargs):
        if request.method != "POST" or request.url != TOKEN:
            raise ValueError("Unexpected OAuth destination")
        kwargs.update(timeout=(5, 30), verify=True)
        response = super().send(request, **kwargs)
        if 300 <= response.status_code < 400:
            response.close()
            raise ValueError("OAuth redirect refused")
        return response


def restrict_tokens(session):
    session.trust_env = False
    for scheme in ("http://", "https://"):
        session.mount(scheme, TokenTransport(max_retries=0))


def private_write(path: Path, text: str):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = path.with_name(f".{uuid4()}.tmp")
    with os.fdopen(
        os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="ascii"
    ) as handle:
        handle.write(text)
    os.replace(tmp, path)


def configure(root, first, repeated):
    if address(first) != repeated:
        raise ValueError("Addresses did not match")
    private_write(root / "private/self.txt", first)


def client_config(root):
    try:
        path = Path(os.environ.get("MEDLYNX_GMAIL_CLIENT_FILE") or root / "private/client.json")
        client = json.loads(path.read_bytes())["installed"]
        if (
            not re.fullmatch(r"[\w.-]+\.apps\.googleusercontent\.com", client["client_id"])
            or not isinstance(client["client_secret"], str)
            or not client["client_secret"].strip()
            or client["token_uri"] != TOKEN
            or client["auth_uri"] != "https://accounts.google.com/o/oauth2/auth"
        ):
            raise ValueError
        return {
            "installed": {
                k: client[k] for k in ("client_id", "client_secret", "auth_uri", "token_uri")
            }
        }
    except (ValueError, KeyError, TypeError, OSError):
        raise ValueError("Missing or invalid Google desktop OAuth configuration") from None


def authorize(root):
    recipient = self_address(root)
    config = client_config(root)
    try:
        flow = InstalledAppFlow.from_client_config(config, [SCOPE], autogenerate_code_verifier=True)
        restrict_tokens(flow.oauth2session)
        credentials = flow.run_local_server(
            host="127.0.0.1",
            port=0,
            timeout_seconds=180,
            authorization_prompt_message=None,
            prompt="consent select_account",
            login_hint=recipient,
            access_type="offline",
        )
        if not credentials.refresh_token or set(
            credentials.granted_scopes or credentials.scopes
        ) != {SCOPE}:
            raise ValueError
        private_write(
            root / "private/token.json",
            json.dumps(
                {
                    "client_id": config["installed"]["client_id"],
                    "recipient": recipient,
                    "scope": SCOPE,
                    "refresh_token": credentials.refresh_token,
                }
            ),
        )
    except Exception:  # noqa: BLE001 - OAuth exceptions can include secrets
        raise ValueError("Local OAuth consent failed or send-only grant unavailable") from None


def access_token(root, recipient):
    config = client_config(root)["installed"]
    saved = json.loads((root / "private/token.json").read_bytes())
    if (
        saved["recipient"] != recipient
        or saved["scope"] != SCOPE
        or saved["client_id"] != config["client_id"]
        or not saved["refresh_token"]
    ):
        raise ValueError("Reauthorize this client and self address")
    credentials = Credentials(
        token=None,
        refresh_token=saved["refresh_token"],
        client_id=config["client_id"],
        client_secret=config["client_secret"],
        token_uri=TOKEN,
        scopes=[SCOPE],
    )
    with requests.Session() as session:
        restrict_tokens(session)
        credentials.refresh(Request(session=session))
    if not credentials.token or set(credentials.granted_scopes or credentials.scopes) != {SCOPE}:
        raise ValueError("Invalid grant")
    return credentials.token


def raw_message(snapshot: Snapshot):
    msg = EmailMessage(policy=SMTP)
    msg["To"] = msg["From"] = snapshot.recipient
    msg["Subject"] = snapshot.subject
    msg.set_content(snapshot.body, charset="utf-8", cte="base64")
    return base64.urlsafe_b64encode(msg.as_bytes()).decode("ascii")


def send_once(root, snapshot: Snapshot, *, transport=None):
    s = Snapshot.model_validate_json(snapshot.model_dump_json())
    Ledger(root).claim_gmail(s)
    try:
        if s.recipient != self_address(root):
            raise ValueError
        raw = raw_message(s)
        token = access_token(root, s.recipient)
        if s.recipient != self_address(root):
            raise ValueError
    except Exception:  # noqa: BLE001 - no message POST has started
        return "failed", None, "oauth_unavailable"

    # No authorized-session auto-refresh/replay, middleware, redirects or HTTP retries.
    try:
        with httpx.Client(
            transport=transport or httpx.HTTPTransport(retries=0, trust_env=False),
            trust_env=False,
            follow_redirects=False,
            timeout=httpx.Timeout(30, connect=5),
        ) as client:
            response = client.post(
                SEND, headers={"Authorization": "Bearer " + token}, json={"raw": raw}
            )
    except httpx.HTTPError:
        return "unknown", None, "transport"
    if response.status_code in {400, 401, 403, 404, 405, 413, 422, 429}:
        return "failed", None, "rejected"
    if response.status_code != 200:
        return "unknown", None, "provider_uncertain"
    try:
        identifier = response.json()["id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", identifier):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return "unknown", None, "invalid_response"
    return "accepted", identifier, None
