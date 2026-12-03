// Password hashing, tokens, CSRF.
import crypto from 'node:crypto';
import { promisify } from 'node:util';
import { COMMON_PASSWORDS } from './commonPasswords.js';

// NFR-07: Argon2id (Node's built-in crypto.argon2), unique 16-byte random salt per password,
// 19 MiB memory, 2 passes, parallelism 1. Stored in the standard PHC string format.
const argon2 = promisify(crypto.argon2);
const PARAMS = { memory: 19456, passes: 2, parallelism: 1, tagLength: 32 };

async function derive(pw, salt, p) {
  return argon2('argon2id', { message: Buffer.from(pw, 'utf8'), nonce: salt, ...p });
}

export async function hashPassword(pw) {
  const salt = crypto.randomBytes(16);
  const tag = await derive(pw, salt, PARAMS);
  const b64 = (b) => b.toString('base64').replace(/=+$/, '');
  return `$argon2id$v=19$m=${PARAMS.memory},t=${PARAMS.passes},p=${PARAMS.parallelism}$${b64(salt)}$${b64(tag)}`;
}

export async function verifyPassword(stored, pw) {
  try {
    const m = /^\$argon2id\$v=19\$m=(\d+),t=(\d+),p=(\d+)\$([A-Za-z0-9+/]+)\$([A-Za-z0-9+/]+)$/.exec(stored);
    if (!m) return false;
    const expected = Buffer.from(m[5], 'base64');
    const tag = await derive(pw, Buffer.from(m[4], 'base64'), {
      memory: Number(m[1]), passes: Number(m[2]), parallelism: Number(m[3]), tagLength: expected.length,
    });
    return crypto.timingSafeEqual(tag, expected);
  } catch {
    return false;
  }
}
// Used when the email is unknown so that login takes the same time either way (no enumeration).
let dummyHash;
export async function dummyVerify(pw) {
  dummyHash ??= await hashPassword('dummy-password-for-timing');
  await verifyPassword(dummyHash, pw);
  return false;
}

export function isCommonPassword(pw) {
  return COMMON_PASSWORDS.has(pw.toLowerCase());
}

/** Random token (base64url) and its SHA-256 hash; only the hash is stored (FR-04, FR-20). */
export function newToken(bytes = 32) {
  const token = crypto.randomBytes(bytes).toString('base64url');
  return { token, tokenHash: sha256(token) };
}
export const sha256 = (s) => crypto.createHash('sha256').update(s).digest('hex');

// ---- CSRF: synchronizer token stored in the session (NFR-23)
export function csrfToken(req) {
  if (!req.session.csrf) req.session.csrf = crypto.randomBytes(32).toString('base64url');
  return req.session.csrf;
}

export function csrfValid(req) {
  const expected = req.session?.csrf;
  const got = req.body?._csrf;
  if (typeof expected !== 'string' || typeof got !== 'string') return false;
  const a = Buffer.from(expected);
  const b = Buffer.from(got);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

/** Global CSRF check for urlencoded POSTs. Multipart routes call csrfCheck after multer has parsed the body. */
export function csrfMiddleware(req, res, next) {
  if (req.method !== 'POST') return next();
  if (req.is('multipart/form-data')) return next();
  return csrfCheck(req, res, next);
}

export function csrfCheck(req, res, next) {
  if (csrfValid(req)) return next();
  req.app.locals.logger && req.app.locals.logger.warn({ type: 'security', event: 'csrf_rejected', ip: req.ip, path: req.path });
  res.status(403).render('error', { title: 'Request blocked', message: 'Your form expired or was not sent from SplitSafe. Go back, reload the page and try again.' });
}

/** FR-06 / AI-15: only allow a relative path inside the app as a return URL. */
export function safeReturnTo(p) {
  return typeof p === 'string' && /^\/(?![/\\])[\w\-./?=&%]*$/.test(p) ? p : '/';
}

/** FR-24 / AI-21: neutralise spreadsheet formulas in CSV cells. */
export function csvCell(v) {
  let s = String(v ?? '');
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return `"${s.replace(/"/g, '""')}"`;
}
