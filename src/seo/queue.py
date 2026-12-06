"""Single-host queue for the read-only SEO workflow. Times are UTC Unix seconds."""

from contextlib import closing, contextmanager
from hashlib import sha256
import json
import math
import random
import re
import sqlite3
import time
from uuid import uuid4


class QueueError(ValueError):
    """Invalid scope, state transition, or lease."""


STATIONS = 6
MAX_ATTEMPTS = 3
SCHEMA_VERSION = 1
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}\Z")


def _id(value, field):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise QueueError(f"invalid {field}")
    return value


def _number(value, field, minimum=0):
    if (type(value) not in (float, int) or not math.isfinite(value)
            or value < minimum):
        raise QueueError(f"invalid {field}")
    return value


_DDL = (
    "CREATE TABLE seo_queue_schema (version INTEGER PRIMARY KEY)",
    """CREATE TABLE seo_campaign (
      tenant TEXT, campaign TEXT, brief_sha256 TEXT NOT NULL,
      PRIMARY KEY (tenant,campaign))""",
    """CREATE TABLE seo_job (
      tenant TEXT, campaign TEXT, station INTEGER CHECK(station BETWEEN 1 AND 6),
      state TEXT NOT NULL CHECK(state IN ('PENDING','READY','RUNNING','RETRY_WAIT',
        'BLOCKED','RECONCILE','SUCCEEDED')), attempt INTEGER NOT NULL DEFAULT 0,
      owner TEXT, token TEXT, expires_at REAL, run_after REAL NOT NULL DEFAULT 0,
      last_error TEXT, session_id TEXT, artifact_sha256 TEXT,
      PRIMARY KEY (tenant,campaign,station), UNIQUE (tenant,campaign,session_id),
      FOREIGN KEY (tenant,campaign) REFERENCES seo_campaign (tenant,campaign))""",
    """CREATE TABLE seo_event (
      id INTEGER PRIMARY KEY, tenant TEXT, campaign TEXT, station INTEGER,
      actor TEXT NOT NULL, action TEXT NOT NULL, at REAL NOT NULL, detail TEXT,
      FOREIGN KEY (tenant,campaign) REFERENCES seo_campaign (tenant,campaign))""",
    "CREATE INDEX seo_event_campaign_idx ON seo_event (tenant,campaign,id)",
    """CREATE TRIGGER seo_event_no_update BEFORE UPDATE ON seo_event
       BEGIN SELECT RAISE(ABORT,'immutable audit event'); END""",
    """CREATE TRIGGER seo_event_no_delete BEFORE DELETE ON seo_event
       BEGIN SELECT RAISE(ABORT,'immutable audit event'); END""",
    """CREATE TABLE seo_measurement (
      tenant TEXT, campaign TEXT, measurement TEXT, due_at REAL NOT NULL,
      state TEXT NOT NULL CHECK(state IN ('SCHEDULED','DUE')),
      PRIMARY KEY (tenant,campaign,measurement),
      FOREIGN KEY (tenant,campaign) REFERENCES seo_campaign (tenant,campaign))""",
)


class CampaignQueue:
    """A local trusted worker store. Resolve the authorized private DB before use."""

    def __init__(self, db_path, *, clock=time.time):
        self.path = db_path
        self.clock = clock
        with closing(self._connect()) as conn:
            if conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                raise QueueError("queue requires an on-disk database supporting WAL")
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='seo_queue_schema'"
            ).fetchone()
            if existing:
                versions = conn.execute("SELECT version FROM seo_queue_schema").fetchall()
                if [r[0] for r in versions] != [SCHEMA_VERSION]:
                    raise QueueError("unsupported SEO queue schema version")
            else:
                for statement in _DDL:
                    conn.execute(statement)
                conn.execute("INSERT INTO seo_queue_schema VALUES (?)", (SCHEMA_VERSION,))
            conn.commit()

    def _connect(self):
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    @contextmanager
    def _transaction(self, *, write=True):
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.commit()

    @staticmethod
    def _event(conn, key, at, actor, action, station=None, detail=None):
        conn.execute("""INSERT INTO seo_event
            (tenant,campaign,at,actor,action,station,detail) VALUES(?,?,?,?,?,?,?)""",
                     (*key, at, actor, action, station, detail))

    @staticmethod
    def _key(tenant, campaign):
        return _id(tenant, "tenant"), _id(campaign, "campaign")

    @staticmethod
    def _campaign(conn, key):
        row = conn.execute(
            "SELECT * FROM seo_campaign WHERE tenant=? AND campaign=?", key
        ).fetchone()
        if row is None:
            raise QueueError("campaign unavailable in this tenant")
        return row

    def init(self, tenant, campaign, brief):
        key = self._key(tenant, campaign)
        scope = brief.get("scope") if isinstance(brief, dict) else None
        if not isinstance(scope, (str, list, dict, tuple)) or not scope:
            raise QueueError("campaign brief requires scope")
        if isinstance(scope, str) and not scope.strip():
            raise QueueError("campaign scope is blank")
        if brief.get("tenant_id", tenant) != tenant or brief.get("campaign_id", campaign) != campaign:
            raise QueueError("brief identifiers do not match the campaign")
        encoded = json.dumps(brief, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")
        digest = sha256(encoded).hexdigest()
        with self._transaction() as conn:
            created = conn.execute(
                "INSERT INTO seo_campaign VALUES(?,?,?) ON CONFLICT DO NOTHING", (*key, digest)
            ).rowcount
            if not created:
                if self._campaign(conn, key)["brief_sha256"] != digest:
                    raise QueueError("campaign already exists with different inputs")
                return False
            conn.executemany(
                "INSERT INTO seo_job (tenant,campaign,station,state) VALUES(?,?,?,?)",
                [(*key, s, "READY" if s == 1 else "PENDING") for s in range(1, STATIONS + 1)],
            )
            self._event(conn, key, self.clock(), "scheduler", "INITIALIZED", detail=digest)
        return True

    def _recover(self, conn, key, now):
        expired = conn.execute("""SELECT station,owner,attempt FROM seo_job
            WHERE tenant=? AND campaign=? AND state='RUNNING' AND expires_at<=?""",
                               (*key, now)).fetchall()
        for row in expired:
            state = "BLOCKED" if row["attempt"] >= MAX_ATTEMPTS else "READY"
            conn.execute("""UPDATE seo_job SET state=?,token=NULL,owner=NULL,expires_at=NULL,
                run_after=?,last_error='LEASE_EXPIRED' WHERE tenant=? AND campaign=? AND station=?""",
                         (state, now, *key, row["station"]))
            self._event(conn, key, now, "watchdog", "LEASE_EXPIRED", row["station"], state)
        return len(expired)

    def tick(self, tenant, campaign):
        key = self._key(tenant, campaign)
        with self._transaction() as conn:
            self._campaign(conn, key)
            now = self.clock()
            recovered = self._recover(conn, key, now)
            due = conn.execute("""SELECT measurement FROM seo_measurement WHERE tenant=?
                AND campaign=? AND state='SCHEDULED' AND due_at<=? ORDER BY due_at,measurement""",
                               (*key, now)).fetchall()
            for row in due:
                conn.execute("""UPDATE seo_measurement SET state='DUE' WHERE tenant=?
                    AND campaign=? AND measurement=?""", (*key, row["measurement"]))
                self._event(conn, key, now, "watchdog", "MEASUREMENT_DUE", detail=row["measurement"])
        return {"leases_recovered": recovered, "measurements_due": len(due)}

    def claim(self, tenant, campaign, owner, lease_seconds=300):
        key = self._key(tenant, campaign)
        _id(owner, "owner")
        _number(lease_seconds, "lease_seconds", 1)
        with self._transaction() as conn:
            self._campaign(conn, key)
            now = self.clock()
            self._recover(conn, key, now)
            row = conn.execute("""SELECT station,attempt FROM seo_job j
                WHERE tenant=? AND campaign=? AND state IN ('READY','RETRY_WAIT') AND run_after<=?
                AND NOT EXISTS (SELECT 1 FROM seo_job p WHERE p.tenant=j.tenant AND
                  p.campaign=j.campaign AND p.station<j.station AND p.state!='SUCCEEDED')
                ORDER BY station LIMIT 1""", (*key, now)).fetchone()
            if row is None:
                return None
            station, attempt = row["station"], row["attempt"] + 1
            token, expires = uuid4().hex, now + lease_seconds
            conn.execute("""UPDATE seo_job SET state='RUNNING',attempt=?,owner=?,token=?,expires_at=?
                WHERE tenant=? AND campaign=? AND station=?""",
                         (attempt, owner, token, expires, *key, station))
            self._event(conn, key, now, owner, "CLAIMED", station, str(attempt))
            return dict(tenant=tenant, campaign=campaign, station=station, attempt=attempt,
                        token=token, owner=owner, expires_at=expires)

    @staticmethod
    def _leased(conn, key, token, now):
        if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{32}", token):
            raise QueueError("invalid lease")
        row = conn.execute("""SELECT station,owner,attempt FROM seo_job WHERE tenant=? AND campaign=?
            AND token=? AND state='RUNNING' AND expires_at>?""", (*key, token, now)).fetchone()
        if row is None:
            raise QueueError("expired, stale or unknown lease")
        return row

    def heartbeat(self, tenant, campaign, token, lease_seconds=300):
        key = self._key(tenant, campaign)
        _number(lease_seconds, "lease_seconds", 1)
        with self._transaction() as conn:
            now = self.clock()
            row = self._leased(conn, key, token, now)
            expires = now + lease_seconds
            conn.execute("UPDATE seo_job SET expires_at=? WHERE tenant=? AND campaign=? AND station=?",
                         (expires, *key, row["station"]))
            self._event(conn, key, now, row["owner"], "HEARTBEAT", row["station"])
            return expires

    def complete(self, tenant, campaign, token, session_id, artifact_sha256):
        """Acknowledge only after the caller's evidence gate validates this artifact."""
        key = self._key(tenant, campaign)
        _id(session_id, "session_id")
        if not isinstance(artifact_sha256, str) or not re.fullmatch("[a-f0-9]{64}", artifact_sha256):
            raise QueueError("validated artifact SHA-256 required")
        with self._transaction() as conn:
            now = self.clock()
            row = self._leased(conn, key, token, now)
            self._succeed(conn, key, row["station"], row["owner"], session_id, artifact_sha256, now)

    def _succeed(self, conn, key, station, actor, session_id, artifact_sha256, now):
        if conn.execute("SELECT 1 FROM seo_job WHERE tenant=? AND campaign=? AND session_id=?",
                        (*key, session_id)).fetchone():
            raise QueueError("station session reused in this campaign")
        conn.execute("""UPDATE seo_job SET state='SUCCEEDED',token=NULL,owner=NULL,
            expires_at=NULL,last_error=NULL,session_id=?,artifact_sha256=?
            WHERE tenant=? AND campaign=? AND station=?""", (session_id, artifact_sha256, *key, station))
        self._event(conn, key, now, actor, "SUCCEEDED", station, session_id)
        if station < STATIONS:
            conn.execute("""UPDATE seo_job SET state='READY' WHERE tenant=? AND campaign=?
                AND station=? AND state='PENDING'""", (*key, station + 1))
            self._event(conn, key, now, "scheduler", "READY", station + 1)

    def resolve(self, tenant, campaign, *, station, attempt, resolution_id, actor, reason,
                input_version, evidence_sha256, outcome, session_id=None, artifact_sha256=None):
        """Trusted operator adapter calls this after verifying scope, evidence and actual outcome."""
        key = self._key(tenant, campaign)
        if type(station) is not int or not 1 <= station <= STATIONS or type(attempt) is not int or attempt < 1:
            raise QueueError("invalid station or attempt")
        for digest in (resolution_id, input_version, evidence_sha256):
            if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
                raise QueueError("invalid resolution digest")
        if not isinstance(actor, str) or not actor.strip() or len(actor) > 256:
            raise QueueError("operator identity required")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise QueueError("short operator reason required")
        expected_states = {"FIX_CONFIRMED": "BLOCKED", "NOT_EXECUTED": "RECONCILE",
                           "EXECUTED": "RECONCILE"}
        if outcome not in expected_states:
            raise QueueError("unsupported resolution")
        if outcome == "EXECUTED":
            _id(session_id, "session_id")
            if not isinstance(artifact_sha256, str) or not re.fullmatch("[0-9a-f]{64}", artifact_sha256):
                raise QueueError("verified output SHA-256 required")
        elif session_id is not None or artifact_sha256 is not None:
            raise QueueError("unexecuted operation cannot carry a completed output")
        detail = dict(resolution_id=resolution_id, outcome=outcome, station=station, attempt=attempt,
                      input_version=input_version, evidence_sha256=evidence_sha256, reason=reason,
                      actor=actor, session_id=session_id, artifact_sha256=artifact_sha256,
                      retry_limit=MAX_ATTEMPTS, additional_external_budget=0)
        with self._transaction() as conn:
            if self._campaign(conn, key)["brief_sha256"] != input_version:
                raise QueueError("resolution input version differs from current campaign")
            events = conn.execute("""SELECT detail FROM seo_event WHERE tenant=? AND campaign=?
                AND action='OPERATOR_RESOLUTION'""", key)
            for event in events:
                previous = json.loads(event["detail"])
                if previous.get("resolution_id") == resolution_id:
                    if previous != detail:
                        raise QueueError("resolution ID already used with different inputs")
                    return detail
            row = conn.execute("""SELECT state,attempt FROM seo_job WHERE tenant=? AND campaign=?
                AND station=?""", (*key, station)).fetchone()
            if row is None or row["state"] != expected_states[outcome] or row["attempt"] != attempt:
                raise QueueError("resolution does not match current failed attempt or state")
            now = self.clock()
            if outcome != "EXECUTED" and attempt >= MAX_ATTEMPTS:
                raise QueueError("existing attempt budget exhausted; escalate to campaign owner")
            self._event(conn, key, now, actor, "OPERATOR_RESOLUTION", station,
                        json.dumps(detail, ensure_ascii=False, sort_keys=True))
            if outcome == "EXECUTED":
                self._succeed(conn, key, station, actor, session_id, artifact_sha256, now)
            else:
                conn.execute("""UPDATE seo_job SET state='READY',last_error=NULL,run_after=?
                    WHERE tenant=? AND campaign=? AND station=?""", (now, *key, station))
                self._event(conn, key, now, actor, "READY", station, resolution_id)
        return detail

    def fail(self, tenant, campaign, token, code, retry_after=0):
        key = self._key(tenant, campaign)
        if code not in ("TRANSIENT", "RATE_LIMIT", "AUTH", "DATA", "POLICY", "UNCERTAIN", "INVALID_OUTPUT"):
            raise QueueError("unknown error code")
        _number(retry_after, "retry_after")
        with self._transaction() as conn:
            now = self.clock()
            row = self._leased(conn, key, token, now)
            delay = 0
            if code == "UNCERTAIN":
                state = "RECONCILE"
            elif code in ("TRANSIENT", "RATE_LIMIT") and row["attempt"] < MAX_ATTEMPTS:
                state = "RETRY_WAIT"
                delay = max(retry_after, 2 ** (row["attempt"] - 1) + random.random())
            else:
                state = "BLOCKED"
            conn.execute("""UPDATE seo_job SET state=?,token=NULL,owner=NULL,expires_at=NULL,
                last_error=?,run_after=? WHERE tenant=? AND campaign=? AND station=?""",
                         (state, code, now + delay, *key, row["station"]))
            self._event(conn, key, now, row["owner"], state, row["station"], code)
            return state

    def schedule_measurement(self, tenant, campaign, measurement, due_at):
        key = self._key(tenant, campaign)
        _id(measurement, "measurement")
        _number(due_at, "due_at")
        with self._transaction() as conn:
            self._campaign(conn, key)
            created = conn.execute("""INSERT INTO seo_measurement VALUES(?,?,?,?,'SCHEDULED')
                ON CONFLICT DO NOTHING""", (*key, measurement, due_at)).rowcount
            if not created:
                saved = conn.execute("""SELECT due_at FROM seo_measurement WHERE tenant=?
                    AND campaign=? AND measurement=?""", (*key, measurement)).fetchone()
                if saved["due_at"] != due_at:
                    raise QueueError("measurement already scheduled for a different time")
                return False
            self._event(conn, key, self.clock(), "scheduler", "MEASUREMENT_SCHEDULED", detail=measurement)
        return True

    def status(self, tenant, campaign):
        key = self._key(tenant, campaign)
        with self._transaction(write=False) as conn:
            campaign_row = self._campaign(conn, key)
            jobs = [dict(row) for row in conn.execute("""SELECT station,state,attempt,owner,expires_at,
                run_after,last_error,session_id,artifact_sha256 FROM seo_job
                WHERE tenant=? AND campaign=? ORDER BY station""", key)]
            next_job = next((job for job in jobs if job["state"] != "SUCCEEDED"), None)
            state = next_job["state"] if next_job else "REPORTS_VERIFIED"
            measurements = [dict(row) for row in conn.execute("""SELECT measurement,due_at,state
                FROM seo_measurement WHERE tenant=? AND campaign=? ORDER BY due_at,measurement""", key)]
            return dict(tenant=tenant, campaign=campaign, state=state, jobs=jobs,
                        brief_sha256=campaign_row["brief_sha256"], measurements=measurements)

    def events(self, tenant, campaign):
        key = self._key(tenant, campaign)
        with self._transaction(write=False) as conn:
            self._campaign(conn, key)
            return [dict(row) for row in conn.execute("""SELECT id,tenant,campaign,station,at,
                actor,action,detail FROM seo_event WHERE tenant=? AND campaign=? ORDER BY id""", key)]
