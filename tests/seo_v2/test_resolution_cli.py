import json
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from src.seo.fixture import ROOT, build_report, encode, fixture_inputs
from src.seo.queue import CampaignQueue
from src.seo.resolve import operator_identity


class ResolutionCli(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.q = CampaignQueue(self.base / "queue.sqlite3")
        self.scope = {"tenant": "demo", "campaign": "web-pilot"}
        self.key = (self.scope["tenant"], self.scope["campaign"])
        self.brief, self.routers, self.inputs = fixture_inputs()
        self.q.init(*self.key, {**self.brief, "inputs_sha256": self.inputs})
        self.version = self.q.status(*self.key)["brief_sha256"]
        self.actor = operator_identity()
        self.ops = self.base / "operator-resolutions"
        (self.ops / "evidence").mkdir(parents=True)
        self.authorize(self.actor)

    def authorize(self, actor):
        (self.ops / "operators.json").write_bytes(encode({"grants": [{**self.scope, "actor": actor}]}))

    def command(self, rid, *, success):
        result = subprocess.run([sys.executable, str(ROOT / "scripts/seo-v2.py"), "resolve-job", "--store",
                                 str(self.base), "--tenant", self.key[0], "--campaign", self.key[1],
                                 "--record", rid], capture_output=True, cwd=ROOT, timeout=15)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        return json.loads(result.stderr)

    def blob(self, folder, value):
        raw = encode(value)
        h = sha256(raw).hexdigest()
        (folder / f"{h}.json").write_bytes(raw)
        return h

    def packet(self, outcome, **extra):
        common = {**self.scope, "station": 1, "attempt": 1, "input_version": self.version, "outcome": outcome, **extra}
        proof = self.blob(self.ops / "evidence", {**common, "reference": "receipt from mock provider"})
        return self.blob(self.ops, {**common, "actor": self.actor, "evidence_sha256": proof,
                                    "reason": "Scope checked", "retry_policy": "remaining_attempts",
                                    "additional_external_budget": 0})

    def test_authority_and_evidence_fail_closed(self):
        c = self.q.claim(*self.key, "worker")
        self.q.fail(*self.key, c["token"], "AUTH")
        rid = self.packet("FIX_CONFIRMED")
        self.authorize("another-user")
        self.assertIn("grant", self.command(rid, success=False)["error"])
        self.authorize(self.actor)
        proof = next((self.ops / "evidence").iterdir())
        original = proof.read_bytes()
        proof.write_bytes(original + b" ")
        self.assertIn("digest", self.command(rid, success=False)["error"])
        proof.write_bytes(original)
        self.assertEqual(self.command(rid, success=True)["input_version"], self.version)
        self.assertEqual(self.command(rid, success=True)["actor"], self.actor)
        self.assertEqual(self.q.claim(*self.key, "worker2")["attempt"], 2)

    def test_completed_outcome_needs_replayable_output(self):
        c = self.q.claim(*self.key, "worker")
        self.q.fail(*self.key, c["token"], "UNCERTAIN")
        dest = self.base / "artifacts" / self.key[0] / self.key[1]
        dest.mkdir(parents=True)
        session = "fixture-" + "a" * 32
        invalid = self.blob(dest, {"data": "present"})
        self.command(self.packet("EXECUTED", artifact_sha256=invalid, session_id=session), success=False)
        actual = build_report(1, session, self.routers, self.inputs, [], self.brief)
        digest = self.blob(dest, actual)
        rid = self.packet("EXECUTED", artifact_sha256=digest, session_id=session)
        self.command(rid, success=True)
        self.command(rid, success=True)
        self.assertEqual(self.q.claim(*self.key, "next")["station"], 2)
