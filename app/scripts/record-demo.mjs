// Records the demo video: normal use, then attack use cases, against the LOCAL app with fake seed data.
// Usage: npm run seed && npm start (other terminal, stdout to ../evidence/demo/server-log.jsonl)
//        node scripts/record-demo.mjs
// Output: ../evidence/demo/splitsafe-demo.webm and screenshots ../evidence/demo/NN-*.png
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import puppeteer from 'puppeteer-core';

const BASE = 'http://127.0.0.1:3000';
const OUT = path.resolve('..', 'evidence', 'demo');
const ASSETS = path.resolve('scripts', 'demo-assets');
const PASSWORD = 'demo-password-2026';
fs.mkdirSync(OUT, { recursive: true });
const db = new DatabaseSync(path.resolve('data', 'splitsafe.db'), { readOnly: true });
const one = (sql, ...a) => db.prepare(sql).get(...a);
const ids = {
  flat: one("SELECT id FROM groups WHERE name = 'Flat 12B'").id,
  dave: one("SELECT id FROM groups WHERE name = 'Dave''s private group'").id,
};

// attacker site on another port (same host => same site, so SameSite=Lax still sends the cookie)
const attacker = http.createServer((req, res) => {
  res.writeHead(200, { 'content-type': 'text/html' });
  res.end(fs.readFileSync(path.resolve('scripts', 'demo-attacker', 'index.html')));
}).listen(4000, '127.0.0.1');

const browser = await puppeteer.launch({ executablePath: '/usr/sbin/chromium', headless: true, args: ['--no-sandbox'], defaultViewport: { width: 1280, height: 720 } });
const page = await browser.newPage();
let dialogs = 0;
page.on('dialog', async (d) => { dialogs++; await d.dismiss(); });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

let caption = '';
async function drawCaption() {
  await page.evaluate((t) => {
    if (document.querySelector('header.top')) document.documentElement.style.zoom = '1.3';
    let d = document.getElementById('__cap');
    if (!d) {
      d = document.createElement('div'); d.id = '__cap';
      Object.assign(d.style, { position: 'fixed', left: '0', right: '0', bottom: '0', zIndex: 99999, background: 'rgba(20,30,48,.92)', color: '#fff', font: document.querySelector('header.top') ? '600 16px system-ui,sans-serif' : '600 20px system-ui,sans-serif', padding: '14px 24px', lineHeight: '1.35' });
      document.body.appendChild(d);
    }
    d.innerHTML = t;
  }, caption).catch(() => {});
}
page.on('load', drawCaption);
async function say(text, ms = 2500) { caption = text; await drawCaption(); await wait(ms); }
async function card(title, lines = [], ms = 4000) {
  caption = '';
  await page.goto('about:blank'); await page.setContent(`<html><body style="margin:0;height:100vh;display:flex;flex-direction:column;justify-content:center;padding:0 90px;background:#1f3a5f;color:#fff;font-family:system-ui,sans-serif">
    <div style="font-size:46px;font-weight:700;margin-bottom:24px">${title}</div>
    ${lines.map((l) => `<div style="font-size:24px;margin:6px 0;color:#d6eaf8">${l}</div>`).join('')}</body></html>`);
  await wait(ms);
}
let n = 0;
const shot = async (name) => { n++; await page.screenshot({ path: path.join(OUT, `${String(n).padStart(2, '0')}-${name}.png`) }); };
const scrollTo = (text) => page.evaluate((t) => {
  const el = [...document.querySelectorAll('td')].find((td) => td.textContent.includes(t));
  if (el) el.scrollIntoView({ block: 'center' });
}, text);
const go = (url) => page.goto(url.startsWith('http') ? url : BASE + url, { waitUntil: 'load' });
const click = (sel) => Promise.all([page.waitForNavigation({ waitUntil: 'load' }), page.click(sel)]);
async function login(email, password = PASSWORD) {
  await go('/login');
  await page.type('input[name=email]', email, { delay: 25 });
  await page.type('input[name=password]', password, { delay: 25 });
  await click('main button');
}
const logout = () => click('header form[action="/logout"] button');
async function addExpense({ description, amount, receipt }) {
  await go(`/groups/${ids.flat}/expenses/new`);
  await page.type('input[name=description]', description, { delay: 20 });
  await page.type('input[name=amount]', amount, { delay: 40 });
  await page.$eval('input[name=date]', (el) => { el.value = '2026-12-03'; });
  if (receipt) await (await page.$('input[name=receipt]')).uploadFile(path.join(ASSETS, receipt));
  await wait(600);
  await click('form.card button');
}
const expenseId = (description) => one('SELECT id FROM expenses WHERE description = ? ORDER BY created_at DESC', description).id;

const recorder = await page.screencast({ path: path.join(OUT, 'splitsafe-demo.webm') });

await card('SplitSafe – demo', ['Shared-expense app · CS424 Secure Software Design', 'Normal use, then 6 attack use cases', 'Local app (127.0.0.1) with fake seed data'], 4500);

// 1 ---------------------------------------------------------------- normal use
await card('1 · Normal use', ['Alice records a shared expense with a receipt']);
await say('Alice logs in (password hashed with Argon2id; session ID regenerated at login)', 300);
await login('alice@example.test');
await say('Alice\'s groups and her balance in each', 2500);
await shot('dashboard');
await say('Alice adds "Groceries" 45.00, split between all three flatmates, with a PNG receipt', 300);
await addExpense({ description: 'Groceries', amount: '45.00', receipt: 'receipt.png' });
await say('Balances are recomputed in integer cents: "[A] owes [B] [amount]"', 3500);
await shot('group-page');
await scrollTo('Groceries');
await say('The expense and its receipt are listed; only the creator or the organizer sees Edit / Delete', 3500);
await logout();
await say('Bob, another member, logs in', 300);
await login('bob@example.test');
await go('/notifications');
await say('Bob is told WHO changed WHAT, with the amount (FR-18)', 3500);
await shot('notification');

// 2 ---------------------------------------------------------------- IDOR / broken access control
const groceries = expenseId('Groceries');
await card('2 · Attack: broken access control', ['Bob (ordinary member) tampers with URLs', 'Threats T-04 / T-10 · attacker persona AP2']);
await say('Bob types the Edit URL of Alice\'s expense (the button is hidden for him)', 1500);
await go(`/expenses/${groceries}/edit`);
await say('<span style="color:#ffd75e">Blocked: 403 Not allowed</span> – only the creator or the organizer may edit (FR-09), checked on the server', 4000);
await shot('edit-forbidden');
await say('Bob changes the group ID in the address bar to Dave\'s private group', 1500);
await go(`/groups/${ids.dave}`);
await say('<span style="color:#ffd75e">Blocked: 404</span> – non-members get the same answer as for a group that does not exist (FR-17)', 4000);
await shot('idor-404');

// 3 ---------------------------------------------------------------- stored XSS
await card('3 · Attack: stored XSS', ['Bob hides a script in an expense description', 'Threat T-15']);
await say('Bob adds an expense whose description is a script', 300);
await addExpense({ description: '<script>alert(document.cookie)</script>', amount: '1.00' });
await logout();
await say('Alice (the victim) logs in and opens the group…', 300);
await login('alice@example.test');
await go(`/groups/${ids.flat}`);
await scrollTo('<script>');
await say(`<span style="color:#ffd75e">No script ran (${dialogs} alerts)</span> – the payload is shown as plain text: EJS escaping + strict CSP (NFR-25)`, 4500);
await shot('xss-escaped');

// 4 ---------------------------------------------------------------- CSRF
await card('4 · Attack: cross-site request forgery', ['While logged in, Alice visits a malicious page', 'It submits "delete expense" to SplitSafe · Threat T-05']);
await go('http://127.0.0.1:4000/');
await say('Attacker page on another origin (port 4000). Its form POSTs to /expenses/&lt;id&gt;/delete without the CSRF token', 1000);
await page.type('#eid', groceries, { delay: 8 });
await wait(1200);
await shot('csrf-attacker-page');
await click('#f button');
await say('<span style="color:#ffd75e">Blocked: 403 Request blocked</span> – every POST needs the per-session CSRF token (NFR-23)', 4000);
await shot('csrf-blocked');
await go(`/groups/${ids.flat}`);
await scrollTo('Groceries');
await say('Back in SplitSafe: the Groceries expense is still there', 3500);

// 5 ---------------------------------------------------------------- malicious upload
await card('5 · Attack: malicious file upload', ['An HTML page renamed to receipt.png', 'Threat T-07']);
await say('Alice attaches fake-receipt.png – really an HTML page with a script', 300);
await addExpense({ description: 'Taxi', amount: '12.00', receipt: 'fake-receipt.png' });
await say('<span style="color:#ffd75e">Blocked: 400 Upload rejected</span> – the type is read from the file\'s bytes, not its name (FR-28)', 4000);
await shot('upload-rejected');

// 6 ---------------------------------------------------------------- audit trail
await card('6 · Accountability', ['Every change is recorded and cannot be edited', 'Threat T-08 (repudiation)']);
await go(`/groups/${ids.flat}/audit`);
await say('Audit trail: who, when, old and new values (FR-19) – append-only, enforced by database triggers', 4500);
await shot('audit-trail');
await logout();

// 7 ---------------------------------------------------------------- credential stuffing / lockout
await card('7 · Attack: password guessing', ['An attacker tries passwords on Dave\'s account', 'Threat T-01 · attacker persona AP1']);
for (let i = 1; i <= 5; i++) {
  await say(`Wrong password, attempt ${i} of 5`, 200);
  await login('dave@example.test', `guess-number-${i}`);
}
await say('Same generic message every time – no hint whether the email exists (FR-01)', 2500);
await shot('login-generic-error');
await say('Now even the RIGHT password…', 200);
await login('dave@example.test');
await say('<span style="color:#ffd75e">Refused: account locked for 15 minutes</span> after 5 failures; the owner is emailed (NFR-20)', 4000);
await shot('lockout');

const outbox = path.resolve('data', 'outbox');
const mail = !fs.existsSync(outbox) ? null : fs.readdirSync(outbox).sort().map((f) => path.join(outbox, f)).filter((f) => fs.readFileSync(f, 'utf8').includes('dave@example.test') && /lock/i.test(fs.readFileSync(f, 'utf8'))).pop();
if (mail) {
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  caption = 'Lockout email to Dave (local outbox – no real email is sent)';
  await page.goto('about:blank'); await page.setContent(`<pre style="font:22px monospace;padding:60px;white-space:pre-wrap">${esc(fs.readFileSync(mail, 'utf8'))}</pre>`);
  await drawCaption(); await wait(4000);
  await shot('lockout-email');
}

// security log (real lines written by the server during this recording)
const logFile = path.resolve('..', 'evidence', 'demo', 'server-log.jsonl');
if (fs.existsSync(logFile)) {
  const lines = fs.readFileSync(logFile, 'utf8').split('\n').filter((l) => l.includes('"type":"security"'))
    .map((l) => { const o = JSON.parse(l); return `${new Date(o.time).toISOString().slice(11, 19)}  ${o.event.padEnd(16)} ${o.what ? o.what + ' ' : ''}${o.reason || o.path || ''}`; });
  caption = 'Security log written during this demo: events, never passwords or tokens (NFR-21)';
  await page.goto('about:blank'); await page.setContent(`<body style="margin:0;background:#111"><pre style="font:20px monospace;padding:30px 40px;color:#9fe39f;margin:0">${lines.slice(-18).join('\n').replace(/</g, '&lt;')}</pre>`);
  await drawCaption(); await wait(5000);
  await shot('security-log');
}

await card('All attacks blocked', ['Access control: 403 / 404 · XSS: escaped · CSRF: 403', 'Upload: 400 · Guessing: generic error + lockout', 'Every change audited · security events logged'], 4500);
await recorder.stop();
await browser.close();
attacker.close();
console.log('done:', fs.readdirSync(OUT).join(', '));
