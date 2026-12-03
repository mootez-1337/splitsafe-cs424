// Local mail transport: each email is written as a text file to data/outbox/ (no real delivery).
// Mail bodies are not sent to the security log, so reset tokens never appear in logs (NFR-21).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

export function createMailer(outboxDir) {
  const sent = [];
  return {
    sent, // kept in memory for tests
    send(to, subject, body) {
      sent.push({ to, subject, body });
      if (!outboxDir) return;
      fs.mkdirSync(outboxDir, { recursive: true, mode: 0o700 });
      const name = `${Date.now()}-${crypto.randomBytes(4).toString('hex')}.txt`;
      fs.writeFileSync(path.join(outboxDir, name), `To: ${to}\nSubject: ${subject}\n\n${body}\n`, { mode: 0o600 });
    },
  };
}
