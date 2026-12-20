"""Local journal independent of LangGraph. A reservation is never recycled."""

import re
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from filelock import FileLock

from .approval import Reply, Snapshot


def now():
    return datetime.now(UTC).isoformat()


class Ledger:
    def __init__(self, root: Path):
        self.path = root / "delivery.sqlite"

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reviews(
                    approval_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, version INTEGER NOT NULL,
                    payload_hash TEXT NOT NULL, decision TEXT NOT NULL DEFAULT 'pending',
                    decided_at TEXT, UNIQUE(run_id, version)
                );
                CREATE TABLE IF NOT EXISTS deliveries(
                    delivery_id TEXT PRIMARY KEY, approval_id TEXT UNIQUE NOT NULL REFERENCES reviews,
                    run_id TEXT UNIQUE NOT NULL, payload_hash TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('reserved','accepted','failed','unknown')),
                    reserved_at TEXT NOT NULL, started_at TEXT, completed_at TEXT, gmail_id TEXT, error_class TEXT,
                    reconciled_at TEXT, sent_observation TEXT, receipt_confirmed_at TEXT
                );
            """)
            with db:
                yield db

    @staticmethod
    def identity(s):
        return (str(s.approval_id), str(s.run_id), s.version, s.payload_hash)

    def register(self, s: Snapshot):
        with self.connection() as db:
            db.execute(
                "INSERT INTO reviews(approval_id,run_id,version,payload_hash) VALUES(?,?,?,?)",
                self.identity(s),
            )

    def decide(self, s: Snapshot, reply: Reply):
        reply.validate_for(s)
        with self.connection() as db:
            changed = db.execute(
                """UPDATE reviews SET decision=?,decided_at=?
                   WHERE approval_id=? AND run_id=? AND version=? AND payload_hash=?
                   AND decision='pending'""",
                (reply.action, now(), *self.identity(s)),
            )
            if changed.rowcount != 1:
                raise ValueError("Review already consumed or unavailable")

    def reserve(self, snapshot: Snapshot):
        s = Snapshot.model_validate_json(snapshot.model_dump_json())
        key = str(uuid4())
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            match = db.execute(
                """SELECT 1 FROM reviews WHERE approval_id=? AND run_id=? AND version=?
                   AND payload_hash=? AND decision='approve'
                   AND version=(SELECT MAX(version) FROM reviews WHERE run_id=?)""",
                (*self.identity(s), str(s.run_id)),
            ).fetchone()
            if not match:
                raise ValueError("No current approval for this payload")
            inserted = db.execute(
                """INSERT INTO deliveries(delivery_id,approval_id,run_id,payload_hash,status,reserved_at)
                   VALUES(?,?,?,?,'reserved',?) ON CONFLICT DO NOTHING""",
                (key, str(s.approval_id), str(s.run_id), s.payload_hash, now()),
            )
            return key if inserted.rowcount else None

    def claim_gmail(self, s: Snapshot):
        """Consume the one Gmail attempt, even if called outside the graph."""
        with self.connection() as db:
            claim = db.execute(
                """UPDATE deliveries SET started_at=?
                   WHERE approval_id=? AND run_id=? AND payload_hash=?
                   AND status='reserved' AND started_at IS NULL
                   AND EXISTS(SELECT 1 FROM reviews WHERE approval_id=? AND run_id=?
                       AND version=? AND payload_hash=? AND decision='approve')""",
                (now(), str(s.approval_id), str(s.run_id), s.payload_hash, *self.identity(s)),
            )
            if claim.rowcount != 1:
                raise ValueError("No unused approved reservation")

    def finish(self, key, status, gmail_id=None, error=None):
        with self.connection() as db:
            db.execute(
                """UPDATE deliveries SET status=?, completed_at=?, gmail_id=?, error_class=?
                   WHERE delivery_id=? AND status='reserved'""",
                (status, now(), gmail_id, error, key),
            )

    def inspect(self, run_id):
        with self.connection() as db:
            item = db.execute("SELECT * FROM deliveries WHERE run_id=?", (run_id,)).fetchone()
            if not item:
                raise ValueError("No delivery reservation for this run")
            return dict(item)

    def reconcile(self, run_id, observation):
        if observation not in {"seen_sent", "not_seen", "received"}:
            raise ValueError("Unknown observation")
        # Avoid treating a live dispatch as an abandoned reservation.
        run_id = str(UUID(run_id))
        with FileLock(str(self.path.parent / f"{run_id}.lock"), timeout=0), self.connection() as db:
            if observation == "received":
                result = db.execute(
                    """UPDATE deliveries SET receipt_confirmed_at=? WHERE run_id=?
                       AND status != 'failed' AND receipt_confirmed_at IS NULL""",
                    (now(), run_id),
                )
            else:
                result = db.execute(
                    """UPDATE deliveries SET reconciled_at=?, sent_observation=?,
                       status=CASE WHEN status='reserved' THEN 'unknown' ELSE status END,
                       error_class=COALESCE(error_class,CASE WHEN status='reserved' THEN 'interrupted' END)
                       WHERE run_id=? AND status!='failed'""",
                    (now(), observation, run_id),
                )
            if result.rowcount != 1:
                raise ValueError("No matching delivery for this observation")
        return self.inspect(run_id)

    def dispatch(self, snapshot: Snapshot, send):
        key = self.reserve(snapshot)
        if key is not None:
            # No transaction spans the provider call. Unhandled process loss
            # leaves the reservation in place, including after provider success.
            try:
                status, gmail_id, error = send(snapshot)
                if status == "accepted" and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", gmail_id or ""):
                    error = None
                elif status in {"failed", "unknown"} and error in {
                    "oauth_unavailable",
                    "rejected",
                    "transport",
                    "provider_uncertain",
                    "invalid_response",
                }:
                    gmail_id = None
                else:
                    raise ValueError
            except Exception:  # noqa: BLE001 - no safe retry after dispatch starts
                status, gmail_id, error = "unknown", None, "dispatch_interrupted"
            self.finish(key, status, gmail_id, error)
        return self.inspect(str(snapshot.run_id))
