// dawn_chrome_test.mjs - scripts/dawn-chrome.mjs never passes without the shared check having run.
// Runs the real script in a child process with `fetch` answered by the test: no network.
// Usage: node --test .smoke/dawn_chrome_test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));

/** Run the script; `component` is the source the shared address answers with. */
function run(args, component, status = 200) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dawn-chrome-test-'));
  const stub = `globalThis.fetch = async () => new Response(${JSON.stringify(component)}, { status: ${status} });`;
  try {
    const r = spawnSync(process.execPath, ['--import', 'data:text/javascript,' + encodeURIComponent(stub),
      path.join(root, 'scripts/dawn-chrome.mjs'), ...args], { encoding: 'utf8', env: { ...process.env, TMPDIR: tmp } });
    return { ...r, left: fs.readdirSync(tmp) };
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

test('check passes when the component ran and said OK, and leaves no temp files', () => {
  const r = run([], 'console.log("dawn-chrome: OK (v1)", JSON.stringify(process.argv.slice(2)))');
  assert.equal(r.status, 0, r.stderr);
  const [cmd, dir] = JSON.parse(r.stdout.slice(r.stdout.indexOf('[')));
  assert.equal(cmd, 'check', 'check is the default command');
  assert.equal(path.resolve(dir), path.resolve(root));
  assert.deepEqual(r.left, []);
});

test('a component that exits 0 without saying OK fails the check', () => {
  for (const source of ['', 'console.log("something else")']) {
    const r = run(['check'], source);
    assert.equal(r.status, 1);
    assert.match(r.stderr, /component did not run/);
  }
});

test('an unreachable component fails and is never run', () => {
  const r = run(['check'], 'console.log("dawn-chrome: OK")', 503);
  assert.equal(r.status, 1);
  assert.match(r.stderr, /cannot fetch .*HTTP 503/);
  assert.equal(r.stdout, '');
});

test('drift and crashes keep their exit code and message', () => {
  const drift = run(['check'], 'console.error("drift in index.html"); process.exit(3)');
  assert.equal(drift.status, 3);
  assert.match(drift.stderr, /drift in index\.html/);
  assert.notEqual(run(['check'], 'throw new Error("boom")').status, 0);
  assert.equal(run(['check'], 'process.kill(process.pid, "SIGKILL")').status, 1);
});

test('sync is passed through and needs no OK line', () => {
  const r = run(['sync'], 'console.log("ran " + process.argv[2])');
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /ran sync/);
});
