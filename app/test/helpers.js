// Test helpers: an isolated app on an in-memory database with fake users and groups.
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import request from 'supertest';
import { createApp } from '../src/app.js';
import { openDb } from '../src/db/index.js';
import { createLogger } from '../src/logger.js';
import { createMailer } from '../src/mailer.js';
import { hashPassword } from '../src/security.js';
import { splitEqually } from '../src/money.js';

export const PASSWORD = 'test-password-2026';
let cachedHash;

export async function makeApp(overrides = {}) {
  cachedHash ??= await hashPassword(PASSWORD);
  const db = openDb(':memory:');
  const uploadDir = fs.mkdtempSync(path.join(os.tmpdir(), 'splitsafe-up-'));
  const config = {
    env: 'test', production: false, baseUrl: 'http://localhost:3000',
    sessionSecret: crypto.randomBytes(32).toString('hex'), uploadDir, outboxDir: null,
    authLimitPerWindow: 1000, authWindowMs: 15 * 60 * 1000, globalLimitPerMinute: 10000,
    ...overrides,
  };
  const mailer = createMailer(null);
  // capture security log lines for assertions instead of printing them
  const logs = [];
  const logger = createLogger({ level: 'info', destination: { write: (line) => logs.push(JSON.parse(line)) } });
  const built = createApp(config, { db, mailer, logger });

  const users = {};
  for (const k of ['org', 'creator', 'member', 'outsider', 'extra']) {
    users[k] = { id: crypto.randomUUID(), email: `${k}@example.test` };
    db.prepare('INSERT INTO users (id, email, display_name, password_hash, created_at) VALUES (?, ?, ?, ?, ?)')
      .run(users[k].id, users[k].email, k[0].toUpperCase() + k.slice(1), cachedHash, Date.now());
  }
  // group G: org (organizer), creator, member. outsider has its own group H.
  const G = crypto.randomUUID();
  const H = crypto.randomUUID();
  db.prepare('INSERT INTO groups (id, name, organizer_id, created_at) VALUES (?, ?, ?, ?)').run(G, 'Flat', users.org.id, Date.now());
  db.prepare('INSERT INTO groups (id, name, organizer_id, created_at) VALUES (?, ?, ?, ?)').run(H, 'Other', users.outsider.id, Date.now());
  const mem = db.prepare('INSERT INTO memberships (group_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)');
  mem.run(G, users.org.id, 'organizer', Date.now());
  mem.run(G, users.creator.id, 'member', Date.now());
  mem.run(G, users.member.id, 'member', Date.now());
  mem.run(G, users.extra.id, 'member', Date.now()); // zero balance, used for removal tests
  mem.run(H, users.outsider.id, 'organizer', Date.now());

  const addExpense = (gid, by, cents, participants, payer = by) => {
    const id = crypto.randomUUID();
    db.prepare(`INSERT INTO expenses (id, group_id, description, amount_cents, payer_id, created_by, expense_date, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`).run(id, gid, 'Pizza', cents, payer, by, new Date().toISOString().slice(0, 10), Date.now(), Date.now());
    for (const s of splitEqually(cents, participants)) {
      db.prepare('INSERT INTO expense_shares (expense_id, user_id, share_cents) VALUES (?, ?, ?)').run(id, s.userId, s.shareCents);
    }
    return id;
  };
  const E = addExpense(G, users.creator.id, 3000, [users.org.id, users.creator.id, users.member.id]);
  const S = crypto.randomUUID();
  db.prepare('INSERT INTO settlements (id, group_id, from_user, to_user, amount_cents, recorded_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)')
    .run(S, G, users.creator.id, users.org.id, 500, users.creator.id, Date.now());

  // E has a receipt (a real 1x1 PNG) stored outside the web root
  const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=', 'base64');
  fs.writeFileSync(path.join(uploadDir, 'r1.png'), png);
  db.prepare("UPDATE expenses SET receipt_file = 'r1.png', receipt_type = 'image/png' WHERE id = ?").run(E);
  // an active shareable invitation to G
  const I = crypto.randomUUID();
  db.prepare(`INSERT INTO invitations (id, group_id, token_hash, kind, max_uses, created_by, expires_at, created_at)
              VALUES (?, ?, ?, 'link', 10, ?, ?, ?)`).run(I, G, crypto.randomBytes(16).toString('hex'), users.org.id, Date.now() + 864e5, Date.now());

  return { ...built, config, I, png, db, mailer, logs, users, G, H, E, S, addExpense };
}

/** Return a supertest agent; logged in as `who` (key of users) unless who is null. */
export async function agentFor(ctx, who) {
  const agent = request.agent(ctx.app);
  if (who) {
    const token = await csrfFrom(agent, '/login');
    const res = await agent.post('/login').type('form').send({ _csrf: token, email: ctx.users[who].email, password: PASSWORD });
    if (res.status !== 302) throw new Error(`login failed for ${who}: ${res.status}`);
  }
  return agent;
}

export async function csrfFrom(agent, path = '/login') {
  const res = await agent.get(path);
  const m = /name="_csrf" value="([^"]+)"/.exec(res.text);
  if (!m) throw new Error(`no csrf token on ${path} (status ${res.status})`);
  return m[1];
}

/** POST a form with a valid CSRF token (taken from a page the agent can see). */
export async function post(agent, url, body = {}) {
  let token;
  try { token = await csrfFrom(agent, '/privacy'); } catch { token = await csrfFrom(agent, '/login'); }
  return agent.post(url).type('form').send({ _csrf: token, ...body });
}
