// D6: run the five lab attacks against the LOCAL app (fake seed data) with a real browser.
// Usage: npm run seed && npm start  (other terminal)  then: node scripts/d6-attacks.mjs [round]
// Writes screenshots and a JSON log to ../evidence/d6/.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import puppeteer from 'puppeteer-core';

const BASE = 'http://127.0.0.1:3000';
const OUT = path.resolve('..', 'evidence', 'd6');
const ROUND = process.argv[2] || 'run1';
fs.mkdirSync(OUT, { recursive: true });
const db = new DatabaseSync(path.resolve('data', 'splitsafe.db'), { readOnly: true });
const one = (sql, ...a) => db.prepare(sql).get(...a);
const log = [];
const record = (attack, step, data) => { log.push({ attack, step, ...data }); console.log(attack, '|', step, '|', JSON.stringify(data)); };

const ids = {
  alice: one("SELECT id FROM users WHERE email = 'alice@example.test'").id,
  carol: one("SELECT id FROM users WHERE email = 'carol@example.test'").id,
  flat: one("SELECT id FROM groups WHERE name = 'Flat 12B'").id,
  dave: one("SELECT id FROM groups WHERE name = 'Dave''s private group'").id,
};

const browser = await puppeteer.launch({ executablePath: '/usr/sbin/chromium', headless: true, args: ['--no-sandbox'] });
async function session(email) {
  const ctx = await browser.createBrowserContext();
  const page = await ctx.newPage();
  await page.setViewport({ width: 1100, height: 900 });
  page.dialogs = 0;
  page.on('dialog', async (d) => { page.dialogs++; await d.dismiss(); });
  if (email) {
    await page.goto(`${BASE}/login`);
    await page.type('input[name=email]', email);
    await page.type('input[name=password]', 'demo-password-2026');
    await Promise.all([page.waitForNavigation(), page.click('main button')]);
  }
  return page;
}
const shot = async (page, name, fullPage = false) => { await page.screenshot({ path: path.join(OUT, `${ROUND}-${name}.png`), fullPage }); return `${ROUND}-${name}.png`; };
/** Banner at the top of the page so each screenshot says what was sent (added client-side, after the response). */
const banner = (page, text) => page.evaluate((t) => {
  const d = document.createElement('div');
  d.textContent = t;
  d.style.cssText = 'background:#222;color:#ffd75e;font:13px monospace;padding:6px 10px;white-space:pre-wrap';
  document.body.prepend(d);
}, text);

async function fillExpense(page, { description, amount = '1.00' }) {
  await page.goto(`${BASE}/groups/${ids.flat}/expenses/new`);
  await page.$eval('input[name=description]', (el, v) => { el.value = v; }, description);
  await page.$eval('input[name=amount]', (el, v) => { el.value = v; }, amount);
}
const submit = (page) => Promise.all([page.waitForNavigation(), page.$eval('form.card', (f) => f.submit())]);

// ---------------------------------------------------------------- 2.1 SQL injection
{
  const p = await session(null);
  await p.goto(`${BASE}/login`);
  const inj = "' OR '1'='1' --";
  await p.type('input[name=email]', 'x@x.x');
  await p.$eval('input[name=email]', (el, v) => { el.type = 'text'; el.value = v; }, inj);
  await p.type('input[name=password]', "' OR '1'='1");
  const [resp] = await Promise.all([p.waitForNavigation(), p.click('main button')]);
  await banner(p, `POST /login  email=${inj}  password=' OR '1'='1   -> HTTP ${resp.status()}`);
  record('sqli', 'login bypass attempt', { status: resp.status(), screenshot: await shot(p, '2.1-sqli-login') });

  const a = await session('alice@example.test');
  const payload = "x'); DROP TABLE expenses; --";
  const before = one('SELECT COUNT(*) AS n FROM expenses').n;
  await fillExpense(a, { description: payload });
  const [r2] = await submit(a);
  const after = one('SELECT COUNT(*) AS n FROM expenses').n;
  const stored = one('SELECT description FROM expenses WHERE description = ?', payload);
  await banner(a, `POST /groups/:id/expenses description=${payload} -> HTTP ${r2.status()}; expenses before=${before} after=${after}`);
  record('sqli', 'payload in expense description', { status: r2.status(), before, after, storedLiterally: !!stored, screenshot: await shot(a, '2.1-sqli-expense') });

  const r3 = await a.goto(`${BASE}/groups/${encodeURIComponent("1' OR '1'='1")}`);
  await banner(a, `GET /groups/1' OR '1'='1 -> HTTP ${r3.status()}`);
  record('sqli', 'payload in URL id', { status: r3.status(), screenshot: await shot(a, '2.1-sqli-url') });
}

// ---------------------------------------------------------------- 2.2 Mass assignment
{
  const c = await session('carol@example.test'); // Carol: ordinary member of Flat 12B
  await fillExpense(c, { description: 'Mass assignment test', amount: '25.00' });
  await c.$eval('form.card', (f, ids) => {
    for (const [k, v] of Object.entries({ created_by: ids.alice, createdBy: ids.alice, group_id: ids.dave, groupId: ids.dave, amount_cents: '1', version: '99', role: 'organizer' })) {
      const i = document.createElement('input'); i.type = 'hidden'; i.name = k; i.value = v; f.appendChild(i);
    }
  }, ids);
  const [r] = await submit(c);
  const row = one("SELECT created_by, group_id, amount_cents, version FROM expenses WHERE description = 'Mass assignment test'");
  const carolRole = one('SELECT role FROM memberships WHERE group_id = ? AND user_id = ?', ids.flat, ids.carol).role;
  await banner(c, `Extra fields created_by=alice, group_id=dave's group, amount_cents=1, version=99, role=organizer -> HTTP ${r.status()}\n` +
    `Stored: created_by=${row.created_by === ids.carol ? 'carol' : row.created_by} group=${row.group_id === ids.flat ? 'Flat 12B' : row.group_id} amount_cents=${row.amount_cents} version=${row.version}; carol's role=${carolRole}`);
  record('mass', 'extra fields on add expense', {
    status: r.status(), createdByIsCarol: row.created_by === ids.carol, groupIsFlat: row.group_id === ids.flat,
    amount_cents: row.amount_cents, version: row.version, carolRole, screenshot: await shot(c, '2.2-mass-assignment'),
  });

  await c.goto(`${BASE}/groups/new`);
  await c.type('input[name=name]', 'Carol group');
  await c.$eval('form.card', (f, alice) => { const i = document.createElement('input'); i.type = 'hidden'; i.name = 'organizer_id'; i.value = alice; f.appendChild(i); }, ids.alice);
  await submit(c);
  const g = one("SELECT organizer_id FROM groups WHERE name = 'Carol group'");
  record('mass', 'organizer_id on create group', { organizerIsCarol: g.organizer_id === ids.carol });
}

// ---------------------------------------------------------------- 2.3 Stored XSS
{
  const a = await session('alice@example.test');
  const payload = '<script>alert(document.cookie)</script><img src=x onerror="alert(1)">';
  await fillExpense(a, { description: payload });
  await submit(a);
  const b = await session('bob@example.test'); // victim views the group
  const resp = await b.goto(`${BASE}/groups/${ids.flat}`);
  const html = await resp.text();
  await banner(b, `Stored description: ${payload}\nVictim Bob opened the group page: alert dialogs fired = ${b.dialogs}`);
  record('xss', 'stored payload viewed by another member', {
    dialogs: b.dialogs, rawScriptInHtml: html.includes('<script>alert(document.cookie)</script>'),
    escapedInHtml: html.includes('&lt;script&gt;alert(document.cookie)&lt;/script&gt;'),
    csp: resp.headers()['content-security-policy'], screenshot: await shot(b, '2.3-xss', true),
  });
}

// ---------------------------------------------------------------- 2.4 Malicious upload
{
  const a = await session('alice@example.test');
  const upload = async (label, name, type, contentB64) => {
    await a.goto(`${BASE}/groups/${ids.flat}/expenses/new`);
    const res = await a.evaluate(async (name, type, contentB64, label) => {
      const f = document.querySelector('form.card');
      const fd = new FormData(f);
      fd.set('description', label); fd.set('amount', '1.00');
      const bytes = Uint8Array.from(atob(contentB64), (c) => c.charCodeAt(0));
      fd.set('receipt', new Blob([bytes], { type }), name);
      const r = await fetch(f.action, { method: 'POST', body: fd, redirect: 'manual' });
      return { status: r.status === 0 ? 302 : r.status, body: r.type === 'opaqueredirect' ? '' : await r.text() };
    }, name, type, contentB64, label);
    return res;
  };
  const html = Buffer.from('<html><body><script>alert("pwned")</script></body></html>').toString('base64');
  const svg = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><script>alert(2)</script></svg>').toString('base64');
  const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=';
  const big = Buffer.concat([Buffer.from(png, 'base64'), Buffer.alloc(3 * 1024 * 1024)]).toString('base64');
  const results = {
    htmlAsPng: await upload('Upload HTML as PNG', 'receipt.png', 'image/png', html),
    svgScript: await upload('Upload SVG', 'receipt.svg', 'image/svg+xml', svg),
    traversalName: await upload('Upload traversal name', '../../public/evil.png', 'image/png', png),
    tooBig: await upload('Upload 3MB', 'big.png', 'image/png', big),
  };
  const trav = one("SELECT receipt_file FROM expenses WHERE description = 'Upload traversal name'");
  const publicEvil = fs.existsSync(path.resolve('public', 'evil.png'));
  for (const [k, v] of Object.entries(results)) record('upload', k, { status: v.status });
  record('upload', 'stored name for traversal attempt', { storedAs: trav?.receipt_file, publicEvilExists: publicEvil });
  await a.setContent(`<pre style="font:14px monospace;padding:12px">${[
    'POST /groups/:id/expenses (multipart, field "receipt"):',
    `  receipt.png containing HTML/script   -> HTTP ${results.htmlAsPng.status}`,
    `  receipt.svg with onload script        -> HTTP ${results.svgScript.status}`,
    `  real PNG named ../../public/evil.png  -> HTTP ${results.traversalName.status}, stored as ${trav?.receipt_file}`,
    `  3 MB PNG                              -> HTTP ${results.tooBig.status}`,
    `  public/evil.png exists afterwards?    ${publicEvil}`,
  ].join('\n').replace(/</g, '&lt;')}</pre>`);
  record('upload', 'summary', { screenshot: await shot(a, '2.4-upload') });
  const r = await a.goto(`${BASE}/groups/${ids.flat}/expenses/new`);
  void r;
}

// ---------------------------------------------------------------- 2.5 CSRF
{
  // attacker page on http://127.0.0.1:4000 (same site as 127.0.0.1:3000, so SameSite=Lax still sends the cookie;
  // only the CSRF token can stop it)
  const target = one("SELECT id, version FROM expenses WHERE description = 'Rent November'");
  const evil = `<html><body><h1>Win a free trip!</h1>
    <form id="f" method="POST" action="${BASE}/expenses/${target.id}/delete"><input name="version" value="${target.version}"></form>
    <script>document.getElementById('f').submit()</script></body></html>`;
  const srv = http.createServer((req, res) => { res.setHeader('Content-Type', 'text/html'); res.end(evil); }).listen(4000);
  const a = await session('alice@example.test'); // victim is logged in
  const [resp] = await Promise.all([a.waitForNavigation(), a.goto('http://127.0.0.1:4000/')]);
  const still = one('SELECT COUNT(*) AS n FROM expenses WHERE id = ?', target.id).n;
  await banner(a, `Victim Alice (logged in) opened http://127.0.0.1:4000 which auto-POSTs /expenses/<Rent November>/delete without a CSRF token\n-> HTTP ${resp.status()}; expense still exists: ${still === 1}`);
  record('csrf', 'cross-origin auto-submitting form', { status: resp.status(), expenseStillExists: still === 1, screenshot: await shot(a, '2.5-csrf') });
  srv.close();
}

await browser.close();
fs.writeFileSync(path.join(OUT, `${ROUND}-log.json`), JSON.stringify(log, null, 2));
console.log('done ->', OUT);
