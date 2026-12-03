// Security behaviour tests (D6 attacks, D7 authentication checks, SR-C requirements).
import { describe, it, expect } from 'vitest';
import request from 'supertest';
import { makeApp, agentFor, csrfFrom, post, PASSWORD } from './helpers.js';

const today = () => new Date().toISOString().slice(0, 10);
async function addExpense(ctx, agent, fields, file) {
  const token = await csrfFrom(agent, '/privacy');
  let req = agent.post(`/groups/${ctx.G}/expenses`).field('_csrf', token);
  const all = { description: 'Taxi', amount: '12.00', payerId: ctx.users.member.id, participants: [ctx.users.member.id], date: today(), ...fields };
  for (const [k, v] of Object.entries(all)) for (const item of [].concat(v)) req = req.field(k, item);
  if (file) req = req.attach('receipt', file.buffer, { filename: file.name, contentType: file.type });
  return req;
}

describe('input validation and injection (D6)', () => {
  it('SQL injection payload in login is treated as data', async () => {
    const ctx = await makeApp();
    const agent = request.agent(ctx.app);
    const res = await post(agent, '/login', { email: "' OR '1'='1' --", password: "' OR '1'='1" });
    expect(res.status).toBe(401);
    expect(res.text).toContain('Invalid email or password.');
  });

  it('SQL injection payload in an expense description is stored literally', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    const payload = "x'); DROP TABLE expenses; --";
    expect((await addExpense(ctx, agent, { description: payload })).status).toBe(302);
    const row = ctx.db.prepare('SELECT description FROM expenses WHERE description = ?').get(payload);
    expect(row.description).toBe(payload);
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM expenses').get().n).toBe(2);
  });

  it('stored XSS in a description is HTML-escaped on output', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    await addExpense(ctx, agent, { description: '<script>alert(1)</script>' });
    const page = await (await agentFor(ctx, 'org')).get(`/groups/${ctx.G}`);
    expect(page.text).not.toContain('<script>alert(1)</script>');
    expect(page.text).toContain('&lt;script&gt;alert(1)&lt;/script&gt;');
    expect(page.headers['content-security-policy']).toContain("script-src 'self'");
  });

  it('mass assignment: extra fields (createdBy, groupId, amount_cents) are ignored', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    await addExpense(ctx, agent, { description: 'mass', created_by: ctx.users.org.id, createdBy: ctx.users.org.id, groupId: ctx.H, group_id: ctx.H, amount_cents: '1' });
    const row = ctx.db.prepare("SELECT * FROM expenses WHERE description = 'mass'").get();
    expect(row.created_by).toBe(ctx.users.member.id);
    expect(row.group_id).toBe(ctx.G);
    expect(row.amount_cents).toBe(1200);
  });

  it.each([
    [{ amount: '-5' }], [{ amount: '1.234' }], [{ amount: '0' }], [{ amount: '2000000' }], [{ description: '' }],
    [{ description: 'x'.repeat(501) }], [{ date: '2026-02-30' }], [{ date: '1990-01-01' }], [{ participants: [] }],
  ])('rejects invalid expense %j (FR-21)', async (bad) => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    const res = await addExpense(ctx, agent, bad);
    expect(res.status).toBe(400);
  });

  it('rejects a payer or participant who is not a member (FR-21)', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    expect((await addExpense(ctx, agent, { payerId: ctx.users.outsider.id })).status).toBe(400);
    expect((await addExpense(ctx, agent, { participants: [ctx.users.member.id, ctx.users.outsider.id] })).status).toBe(400);
  });
});

describe('receipt upload', () => {
  it('accepts a real PNG and serves it only to members', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    const res = await addExpense(ctx, agent, { description: 'with receipt' }, { buffer: ctx.png, name: 'r.png', type: 'image/png' });
    expect(res.status).toBe(302);
    const row = ctx.db.prepare("SELECT * FROM expenses WHERE description = 'with receipt'").get();
    expect(row.receipt_file).toMatch(/^[0-9a-f-]{36}\.png$/);
    expect((await agent.get(`/expenses/${row.id}/receipt`)).status).toBe(200);
    expect((await (await agentFor(ctx, 'outsider')).get(`/expenses/${row.id}/receipt`)).status).toBe(404);
  });
  it('rejects HTML disguised as an image (magic bytes)', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    const res = await addExpense(ctx, agent, { description: 'evil' }, { buffer: Buffer.from('<html><script>alert(1)</script></html>'), name: 'x.png', type: 'image/png' });
    expect(res.status).toBe(400);
    expect(ctx.db.prepare("SELECT COUNT(*) AS n FROM expenses WHERE description = 'evil'").get().n).toBe(0);
  });
  it('rejects files over 2 MB', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    const big = Buffer.concat([ctx.png, Buffer.alloc(2 * 1024 * 1024)]);
    const res = await addExpense(ctx, agent, { description: 'big' }, { buffer: big, name: 'big.png', type: 'image/png' });
    expect(res.status).toBe(400);
  });
});

describe('CSRF (NFR-23)', () => {
  it('rejects a state-changing POST without a token', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'creator');
    const res = await agent.post(`/expenses/${ctx.E}/delete`).type('form').send({ version: '1' });
    expect(res.status).toBe(403);
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM expenses WHERE id = ?').get(ctx.E).n).toBe(1);
  });
  it('rejects a multipart POST with a wrong token', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    const res = await agent.post(`/groups/${ctx.G}/expenses`).field('_csrf', 'forged').field('description', 'x')
      .field('amount', '1.00').field('payerId', ctx.users.member.id).field('participants', ctx.users.member.id).field('date', today());
    expect(res.status).toBe(403);
  });
});

describe('authentication (FR-01, FR-02, FR-20, FR-27, NFR-07, NFR-20)', () => {
  it('stores Argon2id hashes, never plaintext', async () => {
    const ctx = await makeApp();
    const agent = request.agent(ctx.app);
    await post(agent, '/register', { email: 'new@example.test', displayName: 'New', password: 'a-long-new-password' });
    const u = ctx.db.prepare("SELECT password_hash FROM users WHERE email = 'new@example.test'").get();
    expect(u.password_hash).toMatch(/^\$argon2id\$v=19\$m=19456,t=2,p=1\$/);
    expect(u.password_hash).not.toContain('a-long-new-password');
  });
  it('registration does not reveal existing emails', async () => {
    const ctx = await makeApp();
    const a = await post(request.agent(ctx.app), '/register', { email: 'member@example.test', displayName: 'X', password: 'another-password-1' });
    const b = await post(request.agent(ctx.app), '/register', { email: 'fresh@example.test', displayName: 'X', password: 'another-password-1' });
    expect(a.status).toBe(b.status);
    expect(a.text).toBe(b.text);
  });
  it('rejects short and common passwords', async () => {
    const ctx = await makeApp();
    expect((await post(request.agent(ctx.app), '/register', { email: 'a@example.test', displayName: 'A', password: 'short' })).status).toBe(400);
    expect((await post(request.agent(ctx.app), '/register', { email: 'a@example.test', displayName: 'A', password: 'password123' })).status).toBe(400);
  });
  it('same error for unknown email and wrong password', async () => {
    const ctx = await makeApp();
    const a = await post(request.agent(ctx.app), '/login', { email: 'nobody@example.test', password: 'whatever-123' });
    const b = await post(request.agent(ctx.app), '/login', { email: 'member@example.test', password: 'wrong-password' });
    expect(a.status).toBe(401);
    const strip = (t) => t.replace(/name="_csrf" value="[^"]+"/g, '');
    expect(strip(a.text)).toBe(strip(b.text));
  });
  it('locks the account after 5 failures, even for the right password, and notifies the owner', async () => {
    const ctx = await makeApp();
    for (let i = 0; i < 5; i++) await post(request.agent(ctx.app), '/login', { email: 'member@example.test', password: 'wrong-password' });
    const res = await post(request.agent(ctx.app), '/login', { email: 'member@example.test', password: PASSWORD });
    expect(res.status).toBe(401);
    expect(ctx.mailer.sent.some((m) => m.to === 'member@example.test' && /locked/.test(m.subject))).toBe(true);
    expect(ctx.logs.some((l) => l.event === 'account_locked')).toBe(true);
  });
  it('rate-limits login attempts per IP (429)', async () => {
    const ctx = await makeApp({ authLimitPerWindow: 3 });
    const agent = request.agent(ctx.app);
    const codes = [];
    for (let i = 0; i < 4; i++) codes.push((await post(agent, '/login', { email: `x${i}@example.test`, password: 'nope-nope-nope' })).status);
    expect(codes.slice(0, 3)).toEqual([401, 401, 401]);
    expect(codes[3]).toBe(429);
  });
  it('regenerates the session ID at login and destroys the session at logout', async () => {
    const ctx = await makeApp();
    const agent = request.agent(ctx.app);
    const pre = await agent.get('/login');
    const before = /ss\.sid=([^;]+)/.exec(pre.headers['set-cookie'][0])[1];
    const token = /name="_csrf" value="([^"]+)"/.exec(pre.text)[1];
    const login = await agent.post('/login').type('form').send({ _csrf: token, email: 'member@example.test', password: PASSWORD });
    const after = /ss\.sid=([^;]+)/.exec(login.headers['set-cookie'][0])[1];
    expect(after).not.toBe(before);
    expect(login.headers['set-cookie'][0]).toMatch(/HttpOnly/);
    expect(login.headers['set-cookie'][0]).toMatch(/SameSite=Lax/);
    const sessions = ctx.db.prepare('SELECT COUNT(*) AS n FROM sessions WHERE user_id = ?').get(ctx.users.member.id).n;
    expect(sessions).toBe(1);
    await post(agent, '/logout');
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM sessions WHERE user_id = ?').get(ctx.users.member.id).n).toBe(0);
    expect((await agent.get('/')).headers.location).toBe('/login');
  });
  it('password reset: same answer for unknown email, single-use hashed token, ends sessions', async () => {
    const ctx = await makeApp();
    const a = await post(request.agent(ctx.app), '/forgot-password', { email: 'nobody@example.test' });
    const b = await post(request.agent(ctx.app), '/forgot-password', { email: 'member@example.test' });
    expect(a.text).toBe(b.text);
    const mail = ctx.mailer.sent.find((m) => m.to === 'member@example.test');
    const token = /reset-password\/([\w-]+)/.exec(mail.body)[1];
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM password_resets WHERE token_hash = ?').get(token).n).toBe(0); // only the hash is stored
    const victim = await agentFor(ctx, 'member');
    const r1 = await post(request.agent(ctx.app), `/reset-password/${token}`, { password: 'brand-new-password-1' });
    expect(r1.status).toBe(200);
    expect((await victim.get('/')).headers.location).toBe('/login'); // old session ended
    const r2 = await post(request.agent(ctx.app), `/reset-password/${token}`, { password: 'another-password-2' });
    expect(r2.status).toBe(400); // single use
  });
  it('password reset sends at most 3 emails per hour per address', async () => {
    const ctx = await makeApp();
    for (let i = 0; i < 5; i++) await post(request.agent(ctx.app), '/forgot-password', { email: 'member@example.test' });
    expect(ctx.mailer.sent.filter((m) => /reset your password/.test(m.subject)).length).toBe(3);
  });
  it('change password requires the current password and ends other sessions (FR-27)', async () => {
    const ctx = await makeApp();
    const other = await agentFor(ctx, 'member');
    const me = await agentFor(ctx, 'member');
    expect((await post(me, '/account/password', { currentPassword: 'wrong-one-xx', newPassword: 'brand-new-password-1' })).status).toBe(400);
    expect((await post(me, '/account/password', { currentPassword: PASSWORD, newPassword: 'brand-new-password-1' })).status).toBe(200);
    expect((await other.get('/')).headers.location).toBe('/login');
    expect((await me.get('/')).status).toBe(200);
  });
  it('the session cookie is Secure in production', async () => {
    const ctx = await makeApp({ production: true, env: 'production' });
    const res = await request(ctx.app).get('/login').set('X-Forwarded-Proto', 'https');
    expect(res.headers['set-cookie'][0]).toMatch(/Secure/);
    expect(res.headers['strict-transport-security']).toMatch(/max-age=31536000/);
  });
});

describe('invitations (FR-04, FR-05, FR-06)', () => {
  async function createLink(ctx) {
    const org = await agentFor(ctx, 'org');
    await post(org, `/groups/${ctx.G}/invitations`, { kind: 'link' });
    const page = await org.get(`/groups/${ctx.G}`);
    return /\/invite\/([\w-]+)/.exec(page.text)[1];
  }
  it('outsider can join with a valid link; token is stored only as a hash', async () => {
    const ctx = await makeApp();
    const token = await createLink(ctx);
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM invitations WHERE token_hash = ?').get(token).n).toBe(0);
    const out = await agentFor(ctx, 'outsider');
    const res = await post(out, `/invite/${token}`);
    expect(res.headers.location).toBe(`/groups/${ctx.G}`);
    expect((await out.get(`/groups/${ctx.G}`)).status).toBe(200);
  });
  it('anonymous visitor is asked to log in and is returned to the invitation', async () => {
    const ctx = await makeApp();
    const token = await createLink(ctx);
    const agent = request.agent(ctx.app);
    expect((await agent.get(`/invite/${token}`)).text).toContain('Log in or create an account first');
    const t = await csrfFrom(agent, '/login');
    const login = await agent.post('/login').type('form').send({ _csrf: t, email: 'outsider@example.test', password: PASSWORD });
    expect(login.headers.location).toBe(`/invite/${token}`);
  });
  it('revoked, expired or guessed tokens are refused', async () => {
    const ctx = await makeApp();
    const token = await createLink(ctx);
    const out = await agentFor(ctx, 'outsider');
    expect((await post(out, '/invite/guessed-token-123')).status).toBe(404);
    ctx.db.prepare('UPDATE invitations SET expires_at = 0').run();
    expect((await post(out, `/invite/${token}`)).status).toBe(404);
  });
  it('an email invitation only works for the invited address', async () => {
    const ctx = await makeApp();
    const org = await agentFor(ctx, 'org');
    await post(org, `/groups/${ctx.G}/invitations`, { kind: 'email', email: 'someone@example.test' });
    const token = /\/invite\/([\w-]+)/.exec(ctx.mailer.sent.at(-1).body)[1];
    expect((await post(await agentFor(ctx, 'outsider'), `/invite/${token}`)).status).toBe(404);
  });
});

describe('business rules', () => {
  it('stale version is rejected with 409 (NFR-05)', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'creator');
    ctx.db.prepare('UPDATE expenses SET version = 2 WHERE id = ?').run(ctx.E);
    const res = await post(agent, `/expenses/${ctx.E}/delete`, { version: '1' });
    expect(res.status).toBe(409);
  });
  it('a member with a non-zero balance cannot leave or be removed (FR-15, FR-16)', async () => {
    const ctx = await makeApp();
    expect((await post(await agentFor(ctx, 'member'), `/groups/${ctx.G}/leave`)).status).toBe(400);
    expect((await post(await agentFor(ctx, 'org'), `/groups/${ctx.G}/members/${ctx.users.member.id}/remove`)).status).toBe(400);
  });
  it('the organizer cannot leave while others remain', async () => {
    const ctx = await makeApp();
    expect((await post(await agentFor(ctx, 'org'), `/groups/${ctx.G}/leave`)).status).toBe(400);
  });
  it('a settlement to yourself is rejected (FR-22)', async () => {
    const ctx = await makeApp();
    const res = await post(await agentFor(ctx, 'member'), `/groups/${ctx.G}/settlements`, { direction: 'paid', otherUserId: ctx.users.member.id, amount: '1.00' });
    expect(res.status).toBe(400);
  });
  it('expense changes notify other members and are written to the audit trail (FR-18, FR-19)', async () => {
    const ctx = await makeApp();
    await addExpense(ctx, await agentFor(ctx, 'member'), { description: 'Cinema' });
    const notes = ctx.db.prepare('SELECT user_id FROM notifications').all().map((n) => n.user_id);
    expect(notes).toContain(ctx.users.org.id);
    expect(notes).not.toContain(ctx.users.member.id);
    expect(ctx.db.prepare("SELECT COUNT(*) AS n FROM audit_log WHERE action = 'expense_added'").get().n).toBe(1);
  });
  it('the audit log is append-only at database level (FR-19)', async () => {
    const ctx = await makeApp();
    ctx.db.prepare("INSERT INTO audit_log (group_id, actor_id, action, created_at) VALUES ('g', 'u', 'x', 1)").run();
    expect(() => ctx.db.prepare('DELETE FROM audit_log').run()).toThrow(/append-only/);
    expect(() => ctx.db.prepare("UPDATE audit_log SET action = 'y'").run()).toThrow(/append-only/);
  });
  it('CSV export neutralises formulas (FR-24)', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    await addExpense(ctx, agent, { description: '=HYPERLINK("http://evil.example")' });
    const csv = await agent.get(`/groups/${ctx.G}/export.csv`);
    expect(csv.text).toContain(`"'=HYPERLINK(""http://evil.example"")"`);
  });
  it('other members see display names, not email addresses (NFR-19)', async () => {
    const ctx = await makeApp();
    const page = await (await agentFor(ctx, 'member')).get(`/groups/${ctx.G}`);
    expect(page.text).not.toContain('org@example.test');
  });
  it('errors show a generic page and no X-Powered-By header (NFR-28)', async () => {
    const ctx = await makeApp();
    const res = await request(ctx.app).get('/does-not-exist');
    expect(res.status).toBe(404);
    expect(res.headers['x-powered-by']).toBeUndefined();
    expect(res.text).not.toMatch(/at .*\.js:\d+/);
  });
});
