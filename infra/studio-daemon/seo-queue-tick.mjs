import fs from 'node:fs/promises';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { fileURLToPath } from 'node:url';

const runFile = promisify(execFile);
const cli = fileURLToPath(new URL('../../scripts/seo-v2.py', import.meta.url));

export function createQueueMonitor({ store = process.env.SEO_V2_STORE, run = runFile } = {}) {
  let latest = { status: store ? 'PENDING' : 'DISABLED', checkedAt: null };
  let inFlight;

  async function check() {
    if (!path.isAbsolute(store) || /^(\\\\|\/\/)/.test(store)) return { status: 'INVALID_STORE' };
    const db = path.join(store, 'queue.sqlite3');
    try {
      const entry = await fs.lstat(db);
      if (!entry.isFile() || entry.isSymbolicLink()) return { status: 'INVALID_STORE' };
    } catch (err) {
      return { status: err.code === 'ENOENT' ? 'WAITING_FOR_CAMPAIGN' : 'INVALID_STORE' };
    }
    try {
      const { stdout } = await run('python', [cli, 'tick', '--store', store], {
        timeout: 30_000, windowsHide: true, maxBuffer: 64 * 1024, encoding: 'utf8',
      });
      const data = JSON.parse(stdout);
      if (!['READY', 'RUNNING', 'RETRY_WAIT', 'BLOCKED', 'RECONCILE', 'REPORTS_VERIFIED'].includes(data.queue_state)) {
        return { status: 'INVALID_TICK_RESPONSE' };
      }
      return { status: 'OK', queueState: data.queue_state };
    } catch (err) {
      return { status: err.killed ? 'TICK_TIMEOUT' : 'TICK_ERROR' };
    }
  }

  return {
    health: () => ({ ...latest, running: Boolean(inFlight) }),
    tick() {
      if (!store) return Promise.resolve(latest);
      if (!inFlight) {
        inFlight = check().then(result => {
          latest = { ...result, checkedAt: new Date().toISOString() };
          return latest;
        }).finally(() => { inFlight = undefined; });
      }
      return inFlight;
    },
  };
}
