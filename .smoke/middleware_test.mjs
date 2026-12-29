// middleware_test.mjs - functions/_middleware.js publishes the allowlist and answers 404 for everything else.
// The function is the only thing between the public site and the rest of this repo, which Pages uploads whole.
// Usage: node --test .smoke/middleware_test.mjs     (no dependencies, no network)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const root = new URL('../', import.meta.url);
const read = (p) => fs.readFileSync(new URL(p, root), 'utf8');

// Pages' bundler inlines the two JSON imports; Node wants an import attribute. Inline them here the same way.
async function load(overrides = {}) {
  let src = read('functions/_middleware.js');
  for (const [name, file] of [['routes', '_routes.json'], ['config', 'dawn-publish.json']]) {
    const line = `import ${name} from '../${file}';`;
    assert.ok(src.includes(line), `_middleware.js no longer has: ${line}`);
    const json = overrides[name] ? JSON.stringify(overrides[name]) : read(file);
    src = src.replace(line, () => `const ${name} = ${json};`);
  }
  return import('data:text/javascript;base64,' + Buffer.from(src).toString('base64'));
}

const mw = await load();

function context(path, method = 'GET') {
  const calls = { next: 0, assets: [] };
  return {
    calls,
    request: new Request('https://openpaper.dawnstudio.app' + path, { method }),
    next: () => { calls.next++; return new Response('served'); },
    env: { ASSETS: { fetch: async (url) => { calls.assets.push(String(url)); return new Response('<h1>not found page</h1>'); } } },
  };
}

test('every repo-only file answers 404', async () => {
  for (const path of ['/README.md', '/README.en.md', '/_routes.json', '/dawn-publish.json', '/functions/_middleware.js',
    '/scripts/dawn-chrome.mjs', '/.smoke/check-site.py', '/.github/workflows/smoke.yml', '/.git/config', '/.env']) {
    const c = context(path);
    const res = await mw.onRequest(c);
    assert.equal(res.status, 404, path);
    assert.equal(c.calls.next, 0, `${path} reached the file server`);
  }
});

test('published paths, and spellings Pages redirects to them, pass through', async () => {
  for (const path of ['/', '/index.html', '/404', '/404.html', '/og.png', '/sitemap.xml', '/papers/cold-gas-giant',
    '/papers/cold-gas-giant.html', '/papers/cold-gas-giant/', '/og.png?v=2']) {
    const c = context(path);
    const res = await mw.onRequest(c);
    assert.equal(res.status, 200, path);
    assert.equal(c.calls.next, 1, path);
  }
});

test('a name that only starts like a published one is not published', () => {
  for (const path of ['/og.png.bak', '/og', '/robots.txt.old', '/papers-draft/x', '/papersx', '/Papers/cold-gas-giant',
    '/index.html.bak', '/private/index.html', '/indexx']) {
    assert.equal(mw.isPublic(path), false, path);
  }
});

test('dot segments cannot climb out of /papers/', async () => {
  for (const path of ['/papers/../README.md', '/papers/%2e%2e/README.md', '/papers/x/../../dawn-publish.json']) {
    const c = context(path);
    assert.equal((await mw.onRequest(c)).status, 404, path);
    assert.equal(c.calls.next, 0, path);
  }
});

test('the 404 is the site page with safe headers and is never cached', async () => {
  const c = context('/README.md?x=1');
  const res = await mw.onRequest(c);
  assert.deepEqual(c.calls.assets, ['https://openpaper.dawnstudio.app/404'], 'must fetch the 404 page, not the asked-for file');
  assert.equal(await res.text(), '<h1>not found page</h1>');
  assert.equal(res.headers.get('content-type'), 'text/html; charset=utf-8');
  assert.equal(res.headers.get('cache-control'), 'no-store');
  assert.equal(res.headers.get('x-content-type-options'), 'nosniff');
  assert.equal(res.headers.get('referrer-policy'), 'strict-origin-when-cross-origin');
});

test('HEAD gets the 404 status with no body', async () => {
  const res = await mw.onRequest(context('/README.md', 'HEAD'));
  assert.equal(res.status, 404);
  assert.equal(res.body, null);
});

test('a path listed in dawn-publish.json functions passes through, exact and wildcard', async () => {
  const m = await load({ config: { functions: ['/api/one', '/hooks/*'] } });
  for (const [path, status] of [['/api/one', 200], ['/api/two', 404], ['/hooks/a/b', 200]]) {
    assert.equal((await m.onRequest(context(path))).status, status, path);
  }
});
