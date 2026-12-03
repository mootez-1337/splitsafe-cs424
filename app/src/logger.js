// Structured JSON security logging (NFR-21). JSON encoding neutralises CR/LF log forging (AI-31).
// Secrets are never passed to the logger; redact is a second line of defence.
import pino from 'pino';

export function createLogger(opts = {}) {
  const options = {
    level: opts.level || process.env.LOG_LEVEL || 'info',
    redact: {
      paths: ['password', 'currentPassword', 'newPassword', 'token', 'sid', 'cookie', 'req.headers.cookie', '*.password', '*.token'],
      censor: '[redacted]',
    },
    base: undefined,
  };
  return opts.destination ? pino(options, opts.destination) : pino(options);
}

/** Log one security event: { event, userId?, ip, ...details } */
export function secEvent(logger, req, event, details = {}) {
  logger.info({ type: 'security', event, userId: req.session?.userId ?? null, ip: req.ip, ...details });
}
