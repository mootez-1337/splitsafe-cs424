// Configuration comes from the environment (.env, git-ignored). See .env.example.
import 'dotenv/config';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

export function loadConfig(overrides = {}) {
  const env = process.env;
  const cfg = {
    env: env.NODE_ENV || 'development',
    port: Number(env.PORT || 3000),
    // AI-07: links in emails are built from this, never from the Host header
    baseUrl: env.BASE_URL || 'http://localhost:3000',
    sessionSecret: env.SESSION_SECRET,
    dbFile: env.DB_FILE || path.join(root, 'data', 'splitsafe.db'),
    uploadDir: env.UPLOAD_DIR || path.join(root, 'data', 'uploads'),
    outboxDir: env.OUTBOX_DIR || path.join(root, 'data', 'outbox'),
    // NFR-20 / NFR-24 limits (tests may override)
    authLimitPerWindow: 10,
    authWindowMs: 15 * 60 * 1000,
    globalLimitPerMinute: 300,
    ...overrides,
  };
  cfg.production = cfg.env === 'production';
  // FR-02: session secret of at least 256 bits from configuration
  if (!cfg.sessionSecret || cfg.sessionSecret.length < 64) {
    throw new Error('SESSION_SECRET must be set to at least 64 hex characters (256 bits). Copy .env.example to .env.');
  }
  return cfg;
}

export const LIMITS = {
  maxGroupsPerUser: 50, // NFR-10
  maxMembersPerGroup: 50, // NFR-10
  idleMs: 30 * 60 * 1000, // FR-02
  absoluteMs: 12 * 60 * 60 * 1000, // FR-02
  lockoutAfter: 5, // NFR-20
  lockoutMs: 15 * 60 * 1000, // NFR-20
  resetTokenMs: 30 * 60 * 1000, // FR-20
  resetsPerEmailPerHour: 3, // FR-20
  inviteMs: 7 * 24 * 60 * 60 * 1000, // FR-04
  linkInviteMaxUses: 10, // FR-04
  receiptMaxBytes: 2 * 1024 * 1024, // NFR-24
};
