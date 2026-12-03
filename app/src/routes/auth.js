// Authentication routes: FR-01, FR-02, FR-06, FR-20, FR-27, NFR-07, NFR-20, NFR-21.
import { Router } from 'express';
import { schemas, parse } from '../validation.js';
import { hashPassword, verifyPassword, dummyVerify, isCommonPassword, newToken, sha256, safeReturnTo } from '../security.js';
import { requireAuth } from '../authz.js';
import { secEvent } from '../logger.js';
import { LIMITS } from '../config.js';

const GENERIC_LOGIN_ERROR = 'Invalid email or password.';

export function authRoutes({ db, repo, logger, mailer, store, config, authLimiter }) {
  const r = Router();

  // ---------- FR-01 register
  r.get('/register', (req, res) => res.render('register', { title: 'Create account', errors: [], values: {} }));

  r.post('/register', authLimiter, async (req, res, next) => {
    try {
      const { data, errors } = parse(schemas.register, req.body);
      const errs = errors || [];
      if (data && isCommonPassword(data.password)) errs.push('This password is too common. Choose another one.');
      if (errs.length) {
        return res.status(400).render('register', { title: 'Create account', errors: errs, values: { email: req.body.email, displayName: req.body.displayName } });
      }
      const existing = repo.userByEmail(data.email);
      if (existing) {
        // AI-01: same response as a new registration; the real owner is told by email instead.
        mailer.send(existing.email, 'SplitSafe: registration attempt',
          'Someone tried to create a SplitSafe account with your email address. If this was you, log in or reset your password.');
        secEvent(logger, req, 'register_existing_email');
      } else {
        const id = repo.uuid();
        db.prepare('INSERT INTO users (id, email, display_name, password_hash, created_at) VALUES (?, ?, ?, ?, ?)')
          .run(id, data.email, data.displayName, await hashPassword(data.password), Date.now());
        secEvent(logger, req, 'register', { newUserId: id });
      }
      res.render('message', { title: 'Check your account', message: 'If this email address can be used, your account has been created and you can now log in. Otherwise, check your email.' });
    } catch (e) { next(e); }
  });

  // ---------- FR-02 login
  r.get('/login', (req, res) => res.render('login', { title: 'Log in', error: null }));

  r.post('/login', authLimiter, async (req, res, next) => {
    try {
      const { data } = parse(schemas.login, req.body);
      const fail = () => res.status(401).render('login', { title: 'Log in', error: GENERIC_LOGIN_ERROR });
      if (!data) return fail();
      const user = repo.userByEmail(data.email);
      if (!user) { await dummyVerify(data.password); secEvent(logger, req, 'login_failed', { reason: 'unknown_email' }); return fail(); }
      if (user.locked_until && user.locked_until > Date.now()) {
        secEvent(logger, req, 'login_locked', { targetUserId: user.id });
        return fail(); // NFR-20: same generic message while locked
      }
      if (!(await verifyPassword(user.password_hash, data.password))) {
        const failed = user.failed_logins + 1;
        if (failed >= LIMITS.lockoutAfter) {
          db.prepare('UPDATE users SET failed_logins = 0, locked_until = ? WHERE id = ?').run(Date.now() + LIMITS.lockoutMs, user.id);
          secEvent(logger, req, 'account_locked', { targetUserId: user.id });
          mailer.send(user.email, 'SplitSafe: account temporarily locked',
            'Your account was locked for 15 minutes after 5 failed login attempts. If this was not you, reset your password: that also unlocks the account.');
        } else {
          db.prepare('UPDATE users SET failed_logins = ? WHERE id = ?').run(failed, user.id);
        }
        secEvent(logger, req, 'login_failed', { targetUserId: user.id });
        return fail();
      }
      db.prepare('UPDATE users SET failed_logins = 0, locked_until = NULL WHERE id = ?').run(user.id);
      const returnTo = safeReturnTo(req.session.returnTo);
      // FR-02: new session ID at login (prevents session fixation)
      req.session.regenerate((err) => {
        if (err) return next(err);
        req.session.userId = user.id;
        req.session.createdAt = Date.now();
        secEvent(logger, req, 'login_success');
        req.session.save((e) => (e ? next(e) : res.redirect(returnTo)));
      });
    } catch (e) { next(e); }
  });

  // FR-02: logout destroys the session on the server
  r.post('/logout', (req, res, next) => {
    secEvent(logger, req, 'logout');
    req.session.destroy((err) => {
      if (err) return next(err);
      res.clearCookie('ss.sid');
      res.redirect('/login');
    });
  });

  // ---------- FR-20 password reset
  r.get('/forgot-password', (req, res) => res.render('forgot', { title: 'Reset password' }));

  r.post('/forgot-password', authLimiter, (req, res) => {
    const { data } = parse(schemas.forgot, req.body);
    const user = data ? repo.userByEmail(data.email) : null;
    if (user) {
      const recent = db.prepare('SELECT COUNT(*) AS n FROM password_resets WHERE user_id = ? AND created_at > ?')
        .get(user.id, Date.now() - 3600e3).n;
      if (recent < LIMITS.resetsPerEmailPerHour) {
        const { token, tokenHash } = newToken(32); // 256 bits
        db.prepare('INSERT INTO password_resets (token_hash, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)')
          .run(tokenHash, user.id, Date.now() + LIMITS.resetTokenMs, Date.now());
        mailer.send(user.email, 'SplitSafe: reset your password',
          `Open this link within 30 minutes to choose a new password:\n${config.baseUrl}/reset-password/${token}`);
        secEvent(logger, req, 'password_reset_requested', { targetUserId: user.id });
      } else {
        secEvent(logger, req, 'password_reset_throttled', { targetUserId: user.id });
      }
    }
    // Same answer whether or not the email exists
    res.render('message', { title: 'Check your email', message: 'If an account exists for this address, we have sent a link to reset the password.' });
  });

  function validReset(token) {
    if (typeof token !== 'string' || token.length > 100) return null;
    const row = db.prepare('SELECT * FROM password_resets WHERE token_hash = ?').get(sha256(token));
    if (!row || row.used_at || row.expires_at < Date.now()) return null;
    return row;
  }

  r.get('/reset-password/:token', (req, res) => {
    if (!validReset(req.params.token)) return res.status(400).render('message', { title: 'Link not valid', message: 'This reset link is invalid or has expired. Request a new one.' });
    res.render('reset', { title: 'Choose a new password', token: req.params.token, errors: [] });
  });

  r.post('/reset-password/:token', authLimiter, async (req, res, next) => {
    try {
      const row = validReset(req.params.token);
      if (!row) return res.status(400).render('message', { title: 'Link not valid', message: 'This reset link is invalid or has expired. Request a new one.' });
      const { data, errors } = parse(schemas.reset, req.body);
      const errs = errors || [];
      if (data && isCommonPassword(data.password)) errs.push('This password is too common. Choose another one.');
      if (errs.length) return res.status(400).render('reset', { title: 'Choose a new password', token: req.params.token, errors: errs });
      const hash = await hashPassword(data.password);
      db.prepare('UPDATE password_resets SET used_at = ? WHERE token_hash = ?').run(Date.now(), row.token_hash);
      db.prepare('UPDATE users SET password_hash = ?, failed_logins = 0, locked_until = NULL WHERE id = ?').run(hash, row.user_id);
      store.destroyUserSessions(row.user_id); // end all sessions
      const user = repo.userById(row.user_id);
      mailer.send(user.email, 'SplitSafe: your password was reset', 'Your password was just reset. If this was not you, reset it again immediately.');
      secEvent(logger, req, 'password_reset_done', { targetUserId: row.user_id });
      res.render('message', { title: 'Password changed', message: 'Your password has been changed. You can now log in.' });
    } catch (e) { next(e); }
  });

  // ---------- FR-27 change password
  r.get('/account/password', requireAuth, (req, res) => res.render('password', { title: 'Change password', errors: [] }));

  r.post('/account/password', requireAuth, async (req, res, next) => {
    try {
      const user = repo.userById(req.session.userId);
      const { data, errors } = parse(schemas.changePassword, req.body);
      const errs = errors || [];
      if (data && !(await verifyPassword(user.password_hash, data.currentPassword))) errs.push('Current password is wrong.');
      if (data && isCommonPassword(data.newPassword)) errs.push('This password is too common. Choose another one.');
      if (errs.length) return res.status(400).render('password', { title: 'Change password', errors: errs });
      db.prepare('UPDATE users SET password_hash = ? WHERE id = ?').run(await hashPassword(data.newPassword), user.id);
      store.destroyUserSessions(user.id, req.sessionID); // end the user's other sessions
      mailer.send(user.email, 'SplitSafe: password changed', 'Your password was changed. If this was not you, reset it immediately.');
      secEvent(logger, req, 'password_changed');
      res.render('message', { title: 'Password changed', message: 'Your password has been changed. Your other sessions were logged out.' });
    } catch (e) { next(e); }
  });

  return r;
}
