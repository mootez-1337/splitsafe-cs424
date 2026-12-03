// Input schemas (zod) for every route that accepts input. Each schema is an explicit allow-list:
// unknown fields (e.g. createdBy, groupId, role) are stripped, which prevents mass assignment (NFR-27).
import { z } from 'zod';
import { parseAmountToCents } from './money.js';

const uuid = z.string().uuid();
const email = z.string().trim().toLowerCase().email().max(254);
const password = z.string().min(10, 'Password must be at least 10 characters').max(128);
const amount = z.string().transform((s, ctx) => {
  const c = parseAmountToCents(s);
  if (c === null || c <= 0 || c > 100000000) {
    ctx.addIssue({ code: 'custom', message: 'Amount must be between 0.01 and 1,000,000.00 with at most two decimals' });
    return z.NEVER;
  }
  return c;
});
const idList = z.union([uuid, z.array(uuid)]).transform((v) => (Array.isArray(v) ? v : [v]));

function validDate(s) {
  const d = new Date(`${s}T00:00:00Z`);
  if (Number.isNaN(d.getTime()) || d.toISOString().slice(0, 10) !== s) return false;
  const now = Date.now();
  return d.getTime() >= now - 10 * 366 * 864e5 && d.getTime() <= now + 864e5;
}

export const schemas = {
  register: z.object({ email, displayName: z.string().trim().min(1).max(50), password }),
  login: z.object({ email: z.string().trim().toLowerCase().max(254), password: z.string().max(128) }),
  forgot: z.object({ email: z.string().trim().toLowerCase().max(254) }),
  reset: z.object({ password }),
  changePassword: z.object({ currentPassword: z.string().max(128), newPassword: password }),
  group: z.object({ name: z.string().trim().min(1, 'Name is required').max(100) }),
  expense: z.object({
    description: z.string().trim().min(1, 'Description is required').max(500),
    amount,
    payerId: uuid,
    participants: idList.refine((a) => a.length > 0 && new Set(a).size === a.length, 'Choose participants without duplicates'),
    date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).refine(validDate, 'Date must be within the last 10 years and not in the future'),
  }),
  expenseVersion: z.object({ version: z.coerce.number().int().positive() }),
  settlement: z.object({
    direction: z.enum(['paid', 'received']),
    otherUserId: uuid,
    amount,
  }),
  invitation: z.object({
    kind: z.enum(['link', 'email']),
    email: z.string().trim().toLowerCase().email().max(254).optional().or(z.literal('')),
  }),
  uuidParam: uuid,
};

/** Parse body with schema; returns { data } or { errors: string[] }. */
export function parse(schema, body) {
  const r = schema.safeParse(body ?? {});
  if (r.success) return { data: r.data };
  return { errors: r.error.issues.map((i) => i.message) };
}
