// Persistent server-side session store in SQLite (FR-02, AI-10).
import session from 'express-session';

export class SqliteStore extends session.Store {
  constructor(db) {
    super();
    this.db = db;
    this.getStmt = db.prepare('SELECT sess, expires_at FROM sessions WHERE sid = ?');
    this.setStmt = db.prepare(
      'INSERT INTO sessions (sid, user_id, sess, expires_at) VALUES (?, ?, ?, ?) ' +
      'ON CONFLICT(sid) DO UPDATE SET user_id = excluded.user_id, sess = excluded.sess, expires_at = excluded.expires_at');
    this.delStmt = db.prepare('DELETE FROM sessions WHERE sid = ?');
    this.touchStmt = db.prepare('UPDATE sessions SET expires_at = ? WHERE sid = ?');
  }

  static expiry(sess) {
    return sess.cookie?.expires ? new Date(sess.cookie.expires).getTime() : Date.now() + 30 * 60 * 1000;
  }

  get(sid, cb) {
    try {
      const row = this.getStmt.get(sid);
      if (!row) return cb(null, null);
      if (row.expires_at < Date.now()) { this.delStmt.run(sid); return cb(null, null); }
      cb(null, JSON.parse(row.sess));
    } catch (e) { cb(e); }
  }

  set(sid, sess, cb) {
    try {
      this.setStmt.run(sid, sess.userId ?? null, JSON.stringify(sess), SqliteStore.expiry(sess));
      cb?.(null);
    } catch (e) { cb?.(e); }
  }

  destroy(sid, cb) {
    try { this.delStmt.run(sid); cb?.(null); } catch (e) { cb?.(e); }
  }

  touch(sid, sess, cb) {
    try { this.touchStmt.run(SqliteStore.expiry(sess), sid); cb?.(null); } catch (e) { cb?.(e); }
  }

  /** End every session of a user except (optionally) one: used after password reset/change (FR-20, FR-27). */
  destroyUserSessions(userId, exceptSid = null) {
    this.db.prepare('DELETE FROM sessions WHERE user_id = ? AND sid IS NOT ?').run(userId, exceptSid);
  }
}
