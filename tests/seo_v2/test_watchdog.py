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
