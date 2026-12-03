// Seed fake demo data (no real people). Usage: npm run seed  (wipes and recreates the local DB)
import fs from 'node:fs';
import crypto from 'node:crypto';
import { loadConfig } from '../src/config.js';
import { openDb, tx } from '../src/db/index.js';
import { createRepo } from '../src/repo.js';
import { hashPassword } from '../src/security.js';
import { splitEqually } from '../src/money.js';

const config = loadConfig();
for (const f of [config.dbFile, `${config.dbFile}-wal`, `${config.dbFile}-shm`]) fs.rmSync(f, { force: true });
fs.rmSync(config.uploadDir, { recursive: true, force: true });
const db = openDb(config.dbFile);
const repo = createRepo(db);
const PASSWORD = 'demo-password-2026';
const hash = await hashPassword(PASSWORD);
const day = (n) => new Date(Date.now() - n * 864e5).toISOString().slice(0, 10);

const users = {};
for (const [key, name] of [['alice', 'Alice'], ['bob', 'Bob'], ['carol', 'Carol'], ['dave', 'Dave']]) {
  users[key] = crypto.randomUUID();
  db.prepare('INSERT INTO users (id, email, display_name, password_hash, created_at) VALUES (?, ?, ?, ?, ?)')
    .run(users[key], `${key}@example.test`, name, hash, Date.now());
}

function group(name, organizer, members) {
  const id = crypto.randomUUID();
  db.prepare('INSERT INTO groups (id, name, organizer_id, created_at) VALUES (?, ?, ?, ?)').run(id, name, users[organizer], Date.now());
  for (const m of [organizer, ...members]) {
    db.prepare('INSERT INTO memberships (group_id, user_id, role, joined_at) VALUES (?, ?, ?, ?)')
      .run(id, users[m], m === organizer ? 'organizer' : 'member', Date.now());
  }
  repo.audit(id, users[organizer], 'group_created', id, null, { name });
  return id;
}

function expense(gid, desc, cents, payer, participants, date) {
  const id = crypto.randomUUID();
  db.prepare(`INSERT INTO expenses (id, group_id, description, amount_cents, payer_id, created_by, expense_date, created_at, updated_at)
              VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`).run(id, gid, desc, cents, users[payer], users[payer], date, Date.now(), Date.now());
  for (const s of splitEqually(cents, participants.map((p) => users[p]))) {
    db.prepare('INSERT INTO expense_shares (expense_id, user_id, share_cents) VALUES (?, ?, ?)').run(id, s.userId, s.shareCents);
  }
  repo.audit(gid, users[payer], 'expense_added', id, null, { description: desc, amount: (cents / 100).toFixed(2) });
}

tx(db, () => {
  const flat = group('Flat 12B', 'alice', ['bob', 'carol']);
  expense(flat, 'Rent November', 120000, 'alice', ['alice', 'bob', 'carol'], day(20));
  expense(flat, 'Electricity bill', 8650, 'bob', ['alice', 'bob', 'carol'], day(12));
  expense(flat, 'Groceries', 4210, 'carol', ['alice', 'bob', 'carol'], day(3));
  db.prepare('INSERT INTO settlements (id, group_id, from_user, to_user, amount_cents, recorded_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)')
    .run(crypto.randomUUID(), flat, users.bob, users.alice, 20000, users.bob, Date.now());

  const trip = group('Trip to Tabarka', 'bob', ['alice', 'dave']);
  expense(trip, 'Guesthouse 2 nights', 45000, 'bob', ['alice', 'bob', 'dave'], day(30));
  expense(trip, 'Fuel', 10000, 'dave', ['alice', 'bob', 'dave'], day(29));

  group("Dave's private group", 'dave', []);
});

console.log('Seeded fake users (password for all: %s):', PASSWORD);
for (const k of Object.keys(users)) console.log(`  ${k}@example.test`);
