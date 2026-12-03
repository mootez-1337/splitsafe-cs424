// Express application factory. Middleware order matters: security headers -> rate limit ->
// body parsing (size-limited) -> session -> absolute timeout -> CSRF -> routes -> 404 -> generic errors.
import express from 'express';
import session from 'express-session';
import helmet from 'helmet';
import rateLimit from 'express-rate-limit';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { openDb } from './db/index.js';
import { createRepo } from './repo.js';
import { createAuthz, NotFound, Forbidden } from './authz.js';
import { SqliteStore } from './sessionStore.js';
import { createLogger } from './logger.js';
import { createMailer } from './mailer.js';
import { csrfMiddleware, csrfToken } from './security.js';
import { authRoutes } from './routes/auth.js';
import { groupRoutes } from './routes/groups.js';
import { LIMITS } from './config.js';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

export function createApp(config, deps = {}) {
  const db = deps.db || openDb(config.dbFile);
  const logger = deps.logger || createLogger();
  const mailer = deps.mailer || createMailer(config.outboxDir);
  const repo = createRepo(db);
  const authz = createAuthz(db, logger);
  const store = new SqliteStore(db);

  const app = express();
  app.locals.logger = logger;
  app.set('view engine', 'ejs');
  app.set('views', path.join(root, 'views'));
  app.disable('x-powered-by'); // NFR-28
  if (config.production) app.set('trust proxy', 1);

  // NFR-08 / NFR-25: security headers. CSP blocks inline scripts; no third-party content at all.
  app.use(helmet({
    contentSecurityPolicy: {
      useDefaults: false,
      directives: {
        defaultSrc: ["'self'"], scriptSrc: ["'self'"], styleSrc: ["'self'"], imgSrc: ["'self'"],
        formAction: ["'self'"], frameAncestors: ["'none'"], objectSrc: ["'none'"], baseUri: ["'none'"],
      },
    },
    referrerPolicy: { policy: 'no-referrer' },
    strictTransportSecurity: config.production ? { maxAge: 31536000, includeSubDomains: true } : false,
  }));

  // NFR-24: general per-client limit
  app.use(rateLimit({ windowMs: 60 * 1000, limit: config.globalLimitPerMinute, standardHeaders: 'draft-7', legacyHeaders: false }));
  // NFR-20: limiter for login, registration, password reset and invitation acceptance
  const authLimiter = rateLimit({
    windowMs: config.authWindowMs, limit: config.authLimitPerWindow, standardHeaders: 'draft-7', legacyHeaders: false,
    handler: (req, res) => {
      logger.info({ type: 'security', event: 'rate_limited', ip: req.ip, path: req.path });
      res.status(429).render('message', { title: 'Too many attempts', message: 'Too many attempts. Wait 15 minutes and try again.' });
    },
  });

  app.use('/static', express.static(path.join(root, 'public'), { index: false }));
  app.use(express.urlencoded({ extended: false, limit: '100kb', parameterLimit: 100 })); // NFR-24

  // FR-02: server-side session in SQLite, secure cookie flags, idle timeout via rolling maxAge
  app.use(session({
    name: 'ss.sid',
    secret: config.sessionSecret,
    store,
    resave: false,
    saveUninitialized: false,
    rolling: true,
    cookie: { httpOnly: true, sameSite: 'lax', secure: config.production, maxAge: LIMITS.idleMs },
  }));

  // FR-02: absolute session lifetime of 12 hours
  app.use((req, res, next) => {
    if (req.session?.userId && Date.now() - (req.session.createdAt || 0) > LIMITS.absoluteMs) {
      return req.session.destroy(() => res.redirect('/login'));
    }
    next();
  });

  // template locals (all output in views uses escaped <%= %>)
  app.use((req, res, next) => {
    res.locals.csrf = () => csrfToken(req);
    res.locals.userId = req.session?.userId || null;
    res.locals.currentUser = req.session?.userId ? repo.userById(req.session.userId) : null;
    res.locals.unread = req.session?.userId ? repo.unreadCount(req.session.userId) : 0;
    if (req.session?.userId && !res.locals.currentUser) { // user row gone: drop the session
      return req.session.destroy(() => res.redirect('/login'));
    }
    next();
  });

  app.use(csrfMiddleware); // NFR-23

  const ctx = { db, repo, authz, logger, mailer, store, config, authLimiter };
  app.get('/privacy', (req, res) => res.render('privacy', { title: 'Privacy notice' })); // NFR-19
  app.use(authRoutes(ctx));
  app.use(groupRoutes(ctx));

  app.use((req, res) => res.status(404).render('message', { title: 'Not found', message: 'This page does not exist or you do not have access to it.' }));

  // NFR-28: generic error pages; details only in the server log
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    if (err instanceof NotFound) {
      return res.status(404).render('message', { title: 'Not found', message: 'This page does not exist or you do not have access to it.' });
    }
    if (err instanceof Forbidden) {
      return res.status(403).render('message', { title: 'Not allowed', message: 'You are not allowed to do this.' });
    }
    logger.error({ err: { message: err.message, stack: err.stack }, path: req.path }, 'unhandled error');
    res.status(500).render('message', { title: 'Something went wrong', message: 'An unexpected error occurred. Please try again later.' });
  });

  return { app, db, repo, mailer, store, logger };
}
