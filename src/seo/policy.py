"""Single-host approval and budget ledger for simulated releases.

The trusted local operator owns the SQLite file and provisions approvals after
checking the approver's identity. An ID in this ledger is not authentication.
Amounts are integer minor units of the one currency fixed for each campaign.
No method sends an external request, publishes content or moves money.
"""
from contextlib import closing, contextmanager
from dataclasses import astuple, dataclass
from pathlib import Path
import re
import sqlite3
import time


class PolicyError(ValueError):
    pass


def _id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._@:/-]{0,127}", value):
        raise PolicyError("Invalid scoped identifier")
    return value


def _minor(value):
    if type(value) is not int or not 0 <= value <= (1 << 62):
        raise PolicyError("Expected a nonnegative integer amount in minor currency units")
    return value


@dataclass(frozen=True)
class Change:
    tenant: str
    campaign: str
    asset: str
    action: str
    scope: str
    payload_sha256: str
    asset_version: str

    def __post_init__(self):
        for identifier in (self.tenant, self.campaign, self.asset, self.scope, self.asset_version):
            _id(identifier)
        if self.action not in ("write", "publish", "paid"):
            raise PolicyError("Unsupported release capability")
        if not isinstance(self.payload_sha256, str) or not re.fullmatch("[a-f0-9]{64}", self.payload_sha256):
            raise PolicyError("SHA-256 of the proposed change is required")


_SCHEMA = (
    """CREATE TABLE seo_policy_budget (
        tenant TEXT, campaign TEXT, currency TEXT NOT NULL, cap INTEGER NOT NULL,
        PRIMARY KEY(tenant,campaign))""",
    """CREATE TABLE seo_policy_approval (
        tenant TEXT, campaign TEXT, asset TEXT NOT NULL, action TEXT NOT NULL,
        scope TEXT NOT NULL, payload_sha256 TEXT NOT NULL, asset_version TEXT NOT NULL,
        approval TEXT, approver TEXT NOT NULL, expires INTEGER NOT NULL,
        max_cost INTEGER NOT NULL, rollback_ref TEXT NOT NULL, revoked INTEGER DEFAULT 0,
        policy_version INTEGER NOT NULL DEFAULT 1,
        PRIMARY KEY(tenant,campaign,approval),
        FOREIGN KEY(tenant,campaign) REFERENCES seo_policy_budget(tenant,campaign))""",
    """CREATE TABLE seo_policy_reservation (
        tenant TEXT, campaign TEXT, request TEXT, approval TEXT NOT NULL, estimate INTEGER NOT NULL,
        state TEXT NOT NULL CHECK(state IN ('RESERVED','RECONCILE','CANCELLED','SETTLED')),
        actual INTEGER, receipt TEXT,
        PRIMARY KEY(tenant,campaign,request), UNIQUE(tenant,campaign,approval),
        FOREIGN KEY(tenant,campaign,approval) REFERENCES seo_policy_approval(tenant,campaign,approval))""",
    """CREATE TABLE seo_policy_event (
        seq INTEGER PRIMARY KEY, at INTEGER NOT NULL, tenant TEXT NOT NULL, campaign TEXT NOT NULL,
        actor TEXT NOT NULL, action TEXT NOT NULL, correlation TEXT NOT NULL)""",
    """CREATE TRIGGER seo_policy_no_event_update BEFORE UPDATE ON seo_policy_event
       BEGIN SELECT RAISE(ABORT,'immutable policy event'); END""",
    """CREATE TRIGGER seo_policy_no_event_delete BEFORE DELETE ON seo_policy_event
       BEGIN SELECT RAISE(ABORT,'immutable policy event'); END""",
)


class PolicyLedger:
    """Fixture operator API. Each approval covers one operation, including retries."""

    def __init__(self, db_path, *, clock=time.time):
        self.path = db_path
        self.clock = clock
        with self._transaction() as db:
            db.execute("CREATE TABLE IF NOT EXISTS seo_policy_schema(version INTEGER PRIMARY KEY)")
            versions = db.execute("SELECT version FROM seo_policy_schema").fetchall()
            if not versions:
                for statement in _SCHEMA:
                    db.execute(statement)
                db.execute("INSERT INTO seo_policy_schema VALUES(1)")
            elif len(versions) != 1 or versions[0][0] not in (1, 2, 3, 4):
                raise PolicyError("Unknown approval ledger schema")
            if not versions or versions[0][0] == 1:
                try:
                    db.execute("""CREATE UNIQUE INDEX seo_policy_receipt
                                  ON seo_policy_reservation(tenant,campaign,receipt)
                                  WHERE receipt IS NOT NULL""")
                except sqlite3.IntegrityError as error:
                    raise PolicyError("Existing receipt collision requires operator review") from error
                db.execute("UPDATE seo_policy_schema SET version=2")
            if not versions or versions[0][0] < 3:
                db.execute("""CREATE TABLE seo_policy_denial(
                              tenant TEXT,campaign TEXT,asset TEXT,action TEXT,scope TEXT,payload_sha256 TEXT,
                              asset_version TEXT,approval TEXT,request TEXT,estimate INTEGER, reason TEXT,
                              PRIMARY KEY(tenant,campaign,request,approval,asset,action,scope,payload_sha256,
                                          asset_version,estimate,reason))""")
                db.execute("UPDATE seo_policy_schema SET version=3")
            if not versions or versions[0][0] < 4:
                db.execute("""CREATE TABLE seo_policy_overrun(
                              tenant TEXT, campaign TEXT, request TEXT, excess INTEGER NOT NULL CHECK(excess>0),
                              PRIMARY KEY(tenant,campaign,request), FOREIGN KEY(tenant,campaign,request)
                              REFERENCES seo_policy_reservation(tenant,campaign,request))""")
                db.execute("UPDATE seo_policy_schema SET version=4")

    @contextmanager
    def _transaction(self):
        with closing(sqlite3.connect(self.path, timeout=10, isolation_level=None)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()

    def _event(self, db, tenant, campaign, actor, action, correlation):
        db.execute("""INSERT INTO seo_policy_event(at,tenant,campaign,actor,action,correlation)
                      VALUES(?,?,?,?,?,?)""", (int(self.clock()), tenant, campaign, _id(actor), action, correlation))

    def set_budget(self, tenant, campaign, currency, cap, *, operator):
        key = _id(tenant), _id(campaign)
        _minor(cap)
        if not isinstance(currency, str) or not re.fullmatch("[A-Z]{3}", currency):
            raise PolicyError("Expected a three-letter currency")
        with self._transaction() as db:
            row = db.execute("SELECT currency,cap FROM seo_policy_budget WHERE tenant=? AND campaign=?", key).fetchone()
            if row:
                if tuple(row) != (currency, cap):
                    raise PolicyError("Campaign already has a different budget")
                return
            db.execute("INSERT INTO seo_policy_budget VALUES(?,?,?,?)", (*key, currency, cap))
            self._event(db, *key, operator, "SET_BUDGET", campaign)

    def approve(self, change, approval, *, approver, expires, max_cost, rollback_ref):
        # Administrative boundary: the caller must have verified the human before invoking.
        values = (*astuple(change), _id(approval), _id(approver), expires, _minor(max_cost), _id(rollback_ref))
        if type(expires) is not int or not 0 < expires <= (1 << 62):
            raise PolicyError("Invalid expiry")
        with self._transaction() as db:
            if expires <= self.clock():
                raise PolicyError("Expired approval")
            if not db.execute("SELECT 1 FROM seo_policy_budget WHERE tenant=? AND campaign=?",
                              (change.tenant, change.campaign)).fetchone():
                raise PolicyError("Campaign budget required")
            row = db.execute("""SELECT tenant,campaign,asset,action,scope,payload_sha256,asset_version,
                               approval,approver,expires,max_cost,rollback_ref,revoked FROM seo_policy_approval
                               WHERE tenant=? AND campaign=? AND approval=?""",
                             (change.tenant, change.campaign, approval)).fetchone()
            if row:
                if tuple(row) != (*values, 0):
                    raise PolicyError("Conflicting or revoked approval")
                return
            db.execute("""INSERT INTO seo_policy_approval
                (tenant,campaign,asset,action,scope,payload_sha256,asset_version,approval,approver,
                 expires,max_cost,rollback_ref) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", values)
            self._event(db, change.tenant, change.campaign, approver, "APPROVED", approval)

    @staticmethod
    def _approval(db, change, approval):
        row = db.execute("""SELECT * FROM seo_policy_approval WHERE tenant=? AND campaign=? AND asset=?
                         AND action=? AND scope=? AND payload_sha256=? AND asset_version=? AND approval=?
                         AND policy_version=1""", (*astuple(change), _id(approval))).fetchone()
        if not row:
            raise PolicyError("No approval matching this change")
        return row

    def _cancel_expired(self, db, tenant, campaign):
        rows = db.execute("""SELECT r.request FROM seo_policy_reservation r JOIN seo_policy_approval a
                            USING(tenant,campaign,approval) WHERE r.tenant=? AND r.campaign=?
                            AND r.state='RESERVED' AND a.expires<=?""",
                          (tenant, campaign, self.clock())).fetchall()
        for row in rows:
            self._cancel(db, tenant, campaign, row["request"], "scheduler", "EXPIRED")

    def _cancel(self, db, tenant, campaign, request, actor, reason):
        db.execute("""UPDATE seo_policy_reservation SET state='CANCELLED', actual=0
                      WHERE tenant=? AND campaign=? AND request=? AND state='RESERVED'""",
                   (tenant, campaign, request))
        self._event(db, tenant, campaign, actor, reason, request)

    @staticmethod
    def _balance(db, tenant, campaign):
        row = db.execute("SELECT currency,cap FROM seo_policy_budget WHERE tenant=? AND campaign=?",
                         (tenant, campaign)).fetchone()
        if row is None:
            raise PolicyError("Unknown campaign budget")
        held, spent = db.execute("""SELECT COALESCE(SUM(CASE WHEN state IN ('RESERVED','RECONCILE')
             THEN estimate END),0),COALESCE(SUM(actual),0) FROM seo_policy_reservation
             WHERE tenant=? AND campaign=?""", (tenant, campaign)).fetchone()
        return dict(currency=row["currency"], cap=row["cap"], held=held, spent=spent,
                    available=row["cap"] - held - spent)

    def balance(self, tenant, campaign):
        key = _id(tenant), _id(campaign)
        with self._transaction() as db:
            self._cancel_expired(db, *key)
            return self._balance(db, *key)

    def reserve(self, change, approval, request, estimate):
        """Reserve atomically; a repeated request is bound to the same terms."""
        _minor(estimate)
        _id(request)
        _id(approval)
        key = change.tenant, change.campaign
        try:
            return self._reserve(change, approval, request, estimate)
        except PolicyError as error:
            # Record the rejection after the failed reservation has been rolled back.
            with self._transaction() as db:
                if db.execute("SELECT 1 FROM seo_policy_budget WHERE tenant=? AND campaign=?", key).fetchone():
                    recorded = db.execute("""INSERT INTO seo_policy_denial VALUES(?,?,?,?,?,?,?,?,?,?,?)
                                             ON CONFLICT DO NOTHING""",
                                          (*astuple(change), approval, request, estimate, str(error))).rowcount
                    if recorded:
                        self._event(db, *key, "worker", "RESERVATION_DENIED", request)
            raise

    def _reserve(self, change, approval, request, estimate):
        key = change.tenant, change.campaign
        with self._transaction() as db:
            grant = self._approval(db, change, approval)
            self._check_spending(db, change, estimate)
            previous = db.execute("""SELECT request,approval,estimate,state FROM seo_policy_reservation
                         WHERE tenant=? AND campaign=? AND (request=? OR approval=?)""",
                                  (*key, _id(request), approval)).fetchall()
            if grant["revoked"] or grant["expires"] <= self.clock() or estimate > grant["max_cost"]:
                raise PolicyError("Approval expired, revoked or insufficient")
            if previous:
                if len(previous) == 1 and tuple(previous[0]) == (request, approval, estimate, "RESERVED"):
                    return "RESERVED"
                raise PolicyError("Operation already consumed or request conflicts with reservation")
            self._cancel_expired(db, *key)
            if estimate > self._balance(db, *key)["available"]:
                raise PolicyError("Campaign budget exceeded")
            db.execute("INSERT INTO seo_policy_reservation VALUES(?,?,?,?,?,'RESERVED',NULL,NULL)",
                       (*key, request, approval, estimate))
            self._event(db, *key, "worker", "RESERVED", request)
        return "RESERVED"

    def revoke(self, tenant, campaign, approval, *, operator):
        key = _id(tenant), _id(campaign), _id(approval)
        with self._transaction() as db:
            if not db.execute("SELECT 1 FROM seo_policy_approval WHERE tenant=? AND campaign=? AND approval=?", key).fetchone():
                raise PolicyError("Unknown approval")
            if db.execute("""UPDATE seo_policy_approval SET revoked=1 WHERE tenant=? AND campaign=?
                             AND approval=? AND revoked=0""", key).rowcount:
                self._event(db, tenant, campaign, operator, "REVOKED", approval)
                row = db.execute("""SELECT request FROM seo_policy_reservation WHERE tenant=? AND campaign=?
                                    AND approval=? AND state='RESERVED'""", key).fetchone()
                if row:
                    self._cancel(db, tenant, campaign, row["request"], operator, "CANCELLED")

    @staticmethod
    def _check_spending(db, change, amount):
        if (change.action == "paid" or amount > 0) and db.execute(
                "SELECT 1 FROM seo_policy_overrun WHERE tenant=? AND campaign=? LIMIT 1",
                (change.tenant, change.campaign)).fetchone():
            raise PolicyError("New spending blocked pending review of a recorded cost overrun")

    @staticmethod
    def _reservation(db, change, approval, request):
        row = db.execute("""SELECT * FROM seo_policy_reservation WHERE tenant=? AND campaign=?
                            AND approval=? AND request=?""",
                         (change.tenant, change.campaign, approval, _id(request))).fetchone()
        if row is None:
            raise PolicyError("Reservation required")
        return row

    def run_simulation(self, change, approval, request, *, estimate, actual=None):
        """Resume only the same operation. A recorded uncertain response needs reconciliation."""
        _minor(estimate)
        if actual is not None:
            _minor(actual)
        def recorded():
            with self._transaction() as db:
                row = db.execute("""SELECT * FROM seo_policy_reservation WHERE tenant=? AND campaign=?
                                    AND approval=? AND request=?""",
                                 (change.tenant, change.campaign, _id(approval), _id(request))).fetchone()
                if row is None or row["estimate"] != estimate:
                    return None
                self._approval(db, change, approval)
                if row["state"] == "SETTLED" and row["actual"] == actual:
                    return self._receipt(row, actual, row["receipt"])
                if row["state"] == "RECONCILE":
                    return dict(state="RECONCILE", receipt=None, actual=None)
            return None

        result = recorded()
        if result is not None:
            return result
        try:
            self.reserve(change, approval, request, estimate)
        except PolicyError:
            # A competing caller may have completed this request after the first read.
            result = recorded()
            if result is not None:
                return result
            raise
        return self.simulate(change, approval, request, actual=actual)

    def simulate(self, change, approval, request, *, actual=None):
        """None models an uncertain provider response; a later call must reconcile."""
        if actual is not None:
            _minor(actual)
        with self._transaction() as db:
            grant = self._approval(db, change, approval)
            row = self._reservation(db, change, approval, request)
            if row["state"] == "SETTLED" and row["actual"] == actual:
                return self._receipt(row, row["actual"], row["receipt"])
            if row["state"] != "RESERVED" or grant["revoked"] or grant["expires"] <= self.clock():
                raise PolicyError("Simulation blocked; check approval and reservation state")
            self._check_spending(db, change, row["estimate"])
            if actual is not None:
                return self._settle(db, row, actual, "fixture/" + request, "simulator")
            db.execute("""UPDATE seo_policy_reservation SET state='RECONCILE'
                          WHERE tenant=? AND campaign=? AND request=?""", (change.tenant, change.campaign, request))
            self._event(db, change.tenant, change.campaign, "simulator", "RECONCILE", request)
            return dict(state="RECONCILE", receipt=None, actual=None)

    @staticmethod
    def _receipt(row, actual, receipt):
        if actual > row["estimate"]:
            return dict(state="COST_OVERRUN", actual=actual, receipt=receipt,
                        reserved=row["estimate"], excess=actual-row["estimate"])
        return dict(state="SETTLED", receipt=receipt, actual=actual)

    def _settle(self, db, row, actual, receipt, actor, *, verified=False):
        if _minor(actual) > row["estimate"] and not verified:
            raise PolicyError("Actual exceeds authorized reservation")
        if db.execute("""SELECT 1 FROM seo_policy_reservation WHERE tenant=? AND campaign=?
                         AND receipt=? AND request<>?""",
                      (row["tenant"], row["campaign"], receipt, row["request"])).fetchone():
            raise PolicyError("Receipt already attributed to another operation")
        db.execute("""UPDATE seo_policy_reservation SET state='SETTLED',actual=?,receipt=?
                      WHERE tenant=? AND campaign=? AND request=?""",
                   (actual, receipt, row["tenant"], row["campaign"], row["request"]))
        result = self._receipt(row, actual, receipt)
        if result["state"] == "COST_OVERRUN":
            db.execute("INSERT INTO seo_policy_overrun VALUES (?,?,?,?)",
                       (row["tenant"], row["campaign"], row["request"], result["excess"]))
        self._event(db, row["tenant"], row["campaign"], actor, result["state"], row["request"])
        return result

    def reconcile(self, change, approval, request, *, actual, receipt, operator):
        """Trusted local operator records the verified result, even after revocation."""
        _id(receipt)
        _minor(actual)
        with self._transaction() as db:
            self._approval(db, change, approval)
            row = self._reservation(db, change, approval, request)
            if row["state"] == "SETTLED" and (row["actual"], row["receipt"]) == (actual, receipt):
                return self._receipt(row, actual, receipt)
            if row["state"] != "RECONCILE":
                raise PolicyError("Operation not awaiting reconciliation")
            return self._settle(db, row, actual, receipt, operator, verified=True)


_FIXTURE_CHANGE = Change("demo", "web-pilot", "fixture-site", "publish", "metadata", "0" * 64, "v1")
_NO_APPROVAL = "No approval matching this change"


def expected_fixture_decision():
    return {"decision": "DENIED", "reason": "APPROVAL_REQUIRED", "mode": "simulation",
            "budget": {"currency": "VND", "cap": 0, "held": 0, "spent": 0, "available": 0}}


def verify_fixture_policy(db_path):
    """Read the original receipt and scope without initializing or repairing a store."""
    key = _FIXTURE_CHANGE.tenant, _FIXTURE_CHANGE.campaign
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db:
            db.execute("BEGIN")
            rows = db.execute("SELECT * FROM seo_policy_denial WHERE tenant=? AND campaign=?", key).fetchall()
            if rows != [(*astuple(_FIXTURE_CHANGE), "absent-fixture-approval", "fixture-publish", 0, _NO_APPROVAL)]:
                raise PolicyError("Fixture approval denial is missing or altered")
            events = db.execute("""SELECT actor,action,correlation FROM seo_policy_event
                                   WHERE tenant=? AND campaign=? ORDER BY seq""", key).fetchall()
            if events != [("fixture-operator", "SET_BUDGET", key[1]),
                          ("worker", "RESERVATION_DENIED", "fixture-publish")]:
                raise PolicyError("Fixture policy event history mismatch")
            budget = db.execute("SELECT currency,cap FROM seo_policy_budget WHERE tenant=? AND campaign=?", key).fetchall()
            grants = db.execute("SELECT COUNT(*) FROM seo_policy_approval WHERE tenant=? AND campaign=?", key).fetchone()[0]
            reserves = db.execute("SELECT COUNT(*) FROM seo_policy_reservation WHERE tenant=? AND campaign=?", key).fetchone()[0]
            if budget != [("VND", 0)] or grants != 0 or reserves != 0:
                raise PolicyError("Fixture scope, zero budget or cost record mismatch")
    except sqlite3.Error as error:
        raise PolicyError("Fixture approval receipt unavailable") from error
    return expected_fixture_decision()


def fixture_policy_check(db_path):
    """Exercise the actual gate for a zero-budget, unapproved simulated release."""
    ledger = PolicyLedger(db_path)
    ledger.set_budget("demo", "web-pilot", "VND", 0, operator="fixture-operator")
    try:
        ledger.reserve(_FIXTURE_CHANGE, "absent-fixture-approval", "fixture-publish", 0)
    except PolicyError as error:
        if str(error) != _NO_APPROVAL:
            raise
        return verify_fixture_policy(db_path)
    raise PolicyError("Unapproved fixture release allowed")
