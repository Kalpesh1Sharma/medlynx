"""Transport and consent simulations. Test credentials never leave this process."""

import base64
import json
import subprocess
from email import policy
from email.parser import BytesParser
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from test_approval import REQUEST, SELF, search

from medlynx import gmail
from medlynx.approval import Reply, Snapshot, address
from medlynx.ledger import Ledger
from medlynx.workflow import execute


@pytest.fixture
def private(tmp_path, monkeypatch):
    monkeypatch.delenv("MEDLYNX_GMAIL_CLIENT_FILE", raising=False)
    gmail.configure(tmp_path, SELF, SELF)
    return tmp_path


@pytest.fixture
def client(private):
    path = private / "private/client.json"
    path.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": "test.apps.googleusercontent.com",
                    "client_secret": "test_only",
                    "token_uri": gmail.TOKEN,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                }
            }
        )
    )
    return path


def test_desktop_consent_only_send(private, client, monkeypatch):
    def run(flow, **kwargs):
        assert kwargs["host"] == "127.0.0.1" and kwargs["port"] == 0
        assert kwargs["login_hint"] == SELF
        url, state = flow.authorization_url()
        query = parse_qs(urlsplit(url).query)
        assert state and query["scope"] == [gmail.SCOPE]
        assert query["code_challenge_method"] == ["S256"]
        return SimpleNamespace(refresh_token="fake", granted_scopes=[gmail.SCOPE])

    monkeypatch.setattr(gmail.InstalledAppFlow, "run_local_server", run)
    gmail.authorize(private)
    token = private / "private/token.json"
    assert json.loads(token.read_text())["recipient"] == SELF

    def refresh(creds, request):
        assert creds.scopes == [gmail.SCOPE]
        creds.token = "access"

    monkeypatch.setattr(gmail.Credentials, "refresh", refresh)
    assert gmail.access_token(private, SELF) == "access"
    with pytest.raises(ValueError):
        gmail.access_token(private, "changed@example.invalid")
    assert "access" not in token.read_text()


@pytest.mark.parametrize("bad", ["token_uri", "auth_uri", "client_id", "client_secret"])
def test_reject_invalid_oauth(private, client, bad):
    data = json.loads(client.read_text())
    data["installed"][bad] = "" if bad == "client_secret" else "https://outside.invalid"
    client.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        gmail.client_config(private)


@pytest.mark.parametrize(
    "invalid",
    [
        "",
        "Name <me@example.invalid>",
        "a@b",
        "a@example.invalid,b@example.invalid",
        "a@example.invalid\nBcc:all@example.invalid",
        "a@example.invalid\r",
        "a..b@example.invalid",
    ],
)
def test_injection(invalid):
    with pytest.raises(ValueError):
        address(invalid)


@pytest.mark.parametrize(
    "response,terminal",
    [
        (200, "accepted"),
        (400, "failed"),
        (401, "failed"),
        (403, "failed"),
        (429, "failed"),
        (503, "unknown"),
        (307, "unknown"),
        ("timeout", "unknown"),
        ("missing_id", "unknown"),
    ],
)
def test_gmail_single_attempt_and_exact_mime(private, monkeypatch, response, terminal):
    db = private / "state.sqlite"
    run = execute(REQUEST, db=db, retrieve=search)
    s = Snapshot.model_validate_json(json.dumps(run["snapshot"]))
    requests = []

    def handle(request):
        requests.append(request)
        if response == "timeout":
            raise httpx.ReadTimeout("private error")
        if response == "missing_id":
            return httpx.Response(200, json={"unexpected": "private error"})
        return httpx.Response(
            response,
            json={"id": "fake_id", "message": "private error"},
            headers={"location": "https://outside.invalid"},
        )

    monkeypatch.setattr(gmail, "access_token", lambda *_: "dummy")

    def send(s):
        return gmail.send_once(private, s, transport=httpx.MockTransport(handle))

    reply = Reply(
        action="approve", approval_id=s.approval_id, version=s.version, payload_hash=s.payload_hash
    )
    out = execute(run_id=run["run_id"], db=db, reply=reply, sender=send)
    assert out["terminal"] == terminal and len(requests) == 1
    assert "private error" not in json.dumps(out)
    assert out["delivery"]["gmail_id"] == ("fake_id" if response == 200 else None)
    request = requests[0]
    assert request.method == "POST" and str(request.url) == gmail.SEND
    assert request.headers["authorization"] == "Bearer dummy"
    mime = base64.urlsafe_b64decode(json.loads(request.content)["raw"])
    msg = BytesParser(policy=policy.default).parsebytes(mime)
    assert str(msg["To"]) == str(msg["From"]) == SELF and str(msg["Subject"]) == s.subject
    assert not msg["Cc"] and not msg["Bcc"]
    assert msg.get_content().replace("\r\n", "\n") == s.body
    assert Ledger(private).dispatch(s, send) == out["delivery"] and len(requests) == 1
    with pytest.raises(ValueError):
        send(s)
    assert len(requests) == 1 and out["delivery"]["started_at"]


def test_missing_credentials_no_post(private):
    run = execute(REQUEST, db=private / "db", retrieve=search)
    s = Snapshot.model_validate_json(json.dumps(run["snapshot"]))
    ledger = Ledger(private)
    with pytest.raises(ValueError):
        gmail.send_once(private, s, transport=httpx.MockTransport(lambda _: pytest.fail("post")))
    ledger.decide(
        s,
        Reply(
            action="approve",
            approval_id=s.approval_id,
            version=s.version,
            payload_hash=s.payload_hash,
        ),
    )
    ledger.reserve(s)
    assert gmail.send_once(
        private, s, transport=httpx.MockTransport(lambda _: pytest.fail("post"))
    ) == ("failed", None, "oauth_unavailable")


def test_git_exclusions():
    for path in (
        ".medlynx/private/self.txt",
        ".medlynx/private/client.json",
        ".medlynx/private/token.json",
        ".medlynx/delivery.sqlite-wal",
        "client_secret_test.json",
        "credentials.json",
        "token.json",
        ".env",
    ):
        subprocess.run(["git", "check-ignore", "-q", path], check=True)


def test_revoked_refresh_does_not_send(private, monkeypatch):
    def revoked(*_):
        raise RuntimeError("private provider detail")

    monkeypatch.setattr(gmail, "access_token", revoked)
    db = private / "state.sqlite"
    out = execute(REQUEST, db=db, retrieve=search)
    s = Snapshot.model_validate_json(json.dumps(out["snapshot"]))
    reply = Reply(
        action="approve", approval_id=s.approval_id, version=s.version, payload_hash=s.payload_hash
    )
    result = execute(
        run_id=out["run_id"],
        db=db,
        reply=reply,
        sender=lambda approved: gmail.send_once(
            private,
            approved,
            transport=httpx.MockTransport(lambda _: pytest.fail("unexpected post")),
        ),
    )
    assert (
        result["terminal"] == "failed" and result["delivery"]["error_class"] == "oauth_unavailable"
    )
    assert "private provider detail" not in str(result)
