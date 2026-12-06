import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[2]
START = """
import { startWatchdogDaemon } from './infra/studio-daemon/watchdog-daemon.mjs';
await startWatchdogDaemon({ queueOnly: true, listenPort: Number(process.argv[1]), heartbeatMs: 120 });
"""


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name) / "store"
        self.state = Path(tmp.name) / "journal"
        self.env = {**os.environ, "SEO_V2_STORE": str(self.store),
                    "SEO_WATCHDOG_STATE_DIR": str(self.state)}

    def start(self, port=0):
        child = subprocess.Popen(["node", "--input-type=module", "-e", START, str(port)],
                                 cwd=ROOT, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self.stop, child)
        return child

    @staticmethod
    def stop(child):
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=8)

    def wait_for(self, child, predicate):
        deadline = time.monotonic() + 12
        while child.poll() is None and time.monotonic() < deadline:
            try:
                lock = json.loads((self.state / "daemon.lock").read_text(encoding="utf-8"))
                if lock["pid"] == child.pid:
                    url = f"http://127.0.0.1:{lock['port']}/api/v1/health"
                    with urlopen(url, timeout=1) as response:
                        health = json.load(response)
                    if predicate(health):
                        return health
            except (FileNotFoundError, OSError, ValueError, URLError):
                pass
            time.sleep(0.04)
        self.fail(f"daemon failed to reach requested health; process exit {child.poll()}")

    def test_health_heartbeat_restart_duplicate_and_missing_database(self):
        owner = self.start()
        health = self.wait_for(owner, lambda h: h["seoQueue"]["status"] == "WAITING_FOR_CAMPAIGN")
        self.assertEqual(health["profile"], "seo-queue")
        self.assertFalse(self.store.exists())
        port = health["port"]
        with self.assertRaises(HTTPError) as missing:
            urlopen(f"http://127.0.0.1:{port}/api/v1/roles", timeout=1)
        self.assertEqual(missing.exception.code, 404)
        rival = self.start(port)
        self.assertNotEqual(rival.wait(timeout=8), 0)
        self.assertIsNone(owner.poll())
        subprocess.run([sys.executable, str(ROOT / "scripts/seo-v2.py"), "step",
                        "--store", str(self.store)], cwd=ROOT, check=True, capture_output=True, timeout=10)
        self.wait_for(owner, lambda h: h["seoQueue"].get("queueState") == "READY")
        self.stop(owner)
        reboot = self.start(port)
        latest = self.wait_for(reboot, lambda h: h["pid"] == reboot.pid and h["seoQueue"]["status"] == "OK")
        self.assertEqual(latest["seoQueue"]["queueState"], "READY")
        records = [json.loads(line) for line in
                   (self.state / "doing_history.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([e["pid"] for e in records if e["eventType"] == "DAEMON_BOOT"], [owner.pid, reboot.pid])
        self.assertTrue(any(e["eventType"] == "WATCHDOG_HEARTBEAT" and e["seoQueue"]["status"] == "OK"
                            for e in records))

    def test_monitor_dedup_timeout_and_disabled(self):
        self.store.mkdir()
        (self.store / "queue.sqlite3").touch()
        code = """
import assert from 'node:assert/strict';
import {createQueueMonitor} from './infra/studio-daemon/seo-queue-tick.mjs';
let calls = 0;
const monitor = createQueueMonitor({ run: async (cmd,args,opts) => {
  assert.equal(cmd, 'python');
  assert.equal(args[1], 'tick');
  assert.equal(opts.timeout, 30000);
  calls += 1;
  await new Promise(done => setTimeout(done, 50));
  throw Object.assign(new Error(), {killed: true});
}});
await Promise.all([monitor.tick(),monitor.tick(),monitor.tick()]);
assert.equal(monitor.health().status,'TICK_TIMEOUT');
assert.equal(calls,1);
assert.equal((await createQueueMonitor({store:''}).tick()).status,'DISABLED');
"""
        subprocess.run(["node", "--input-type=module", "-e", code], env=self.env, cwd=ROOT,
                       check=True, capture_output=True, timeout=10)

    def test_http_readiness_distinguishes_missing_corrupt_and_recovered_database(self):
        owner = self.start()
        health = self.wait_for(owner, lambda h: h["seoQueue"]["status"] == "WAITING_FOR_CAMPAIGN")
        origin = f"http://127.0.0.1:{health['port']}"

        def check(path):
            try:
                response = urlopen(origin + path, timeout=2)
            except HTTPError as error:
                response = error
            with response:
                return response.status, json.load(response)

        self.assertEqual(check("/ready")[0], 503)
        self.store.mkdir()
        db = self.store / "queue.sqlite3"
        db.write_bytes(b"corrupt test db")
        until = time.monotonic() + 10
        while time.monotonic() < until:
            code, result = check("/api/v1/ready")
            if result["reason"] == "TICK_ERROR":
                break
            time.sleep(.04)
        self.assertEqual((code, result["reason"]), (503, "TICK_ERROR"))
        self.assertEqual(check("/live")[0], 200)
        self.assertEqual(check("/api/v1/health")[0], 503)
        recovered = self.store.parent / "restored"
        subprocess.run([sys.executable, str(ROOT / "scripts/seo-v2.py"), "step", "--store", str(recovered)],
                       cwd=ROOT, capture_output=True, check=True, timeout=10)
        (recovered / "queue.sqlite3").replace(db)
        self.wait_for(owner, lambda h: h["ready"])
        self.assertEqual(check("/api/v1/ready")[0], 200)

    def test_scoped_monitor_rejects_partial_scope_and_stale_or_invalid_response(self):
        self.store.mkdir()
        (self.store / "queue.sqlite3").touch()
        code = """
import assert from 'node:assert/strict';
import {createQueueMonitor} from './infra/studio-daemon/seo-queue-tick.mjs';
let now = 1_000, output = '{"queue_state":"READY"}';
const scoped = createQueueMonitor({tenant:'client',campaign:'web',now:()=>now,maxAgeMs:20,
  run: async (cmd,args) => {
    assert.deepEqual(args.slice(1,6), ['campaign-tick','--tenant','client','--campaign','web']);
    return {stdout:output};
  }});
await scoped.tick();
assert.equal(scoped.health().ready,true);
now += 21;
assert.equal(scoped.health().reason,'STALE_TICK');
output = 'bad json';
await scoped.tick();
assert.equal(scoped.health().reason,'INVALID_TICK_RESPONSE');
const partial = createQueueMonitor({tenant:'client',campaign:'',run:()=>assert.fail()});
assert.equal((await partial.tick()).status,'INVALID_SCOPE');
"""
        subprocess.run(["node", "--input-type=module", "-e", code], env=self.env, cwd=ROOT,
                       check=True, capture_output=True, timeout=10)
