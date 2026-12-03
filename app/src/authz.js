// Central authorization service (FR-09, FR-10, FR-15, FR-17, FR-22, NFR-09).
// Deny by default: every route that takes a group/expense/settlement/invitation ID resolves it
// through these functions; a non-member gets the same 404 as for an ID that does not exist.
// Any exception propagates to the error handler, so a failed check denies the request (AI-34).
import { secEvent } from './logger.js';

export class NotFound extends Error {}
export class Forbidden extends Error {}

export function requireAuth(req, res, next) {
  if (req.session?.userId) return next();
  req.session.returnTo = req.originalUrl;
  return res.redirect('/login');
}

export function createAuthz(db, logger) {
  const membershipStmt = db.prepare(
    'SELECT m.role, g.id, g.name, g.organizer_id FROM memberships m JOIN groups g ON g.id = m.group_id ' +
    'WHERE m.group_id = ? AND m.user_id = ? AND m.left_at IS NULL');
  const expenseStmt = db.prepare('SELECT * FROM expenses WHERE id = ?');
  const settlementStmt = db.prepare('SELECT * FROM settlements WHERE id = ?');

  function deny(req, what, id) {
    secEvent(logger, req, 'access_denied', { what, id });
    throw new NotFound();
  }

  return {
    /** Membership of the current user in group gid, or 404. */
    member(req, gid) {
      const m = typeof gid === 'string' ? membershipStmt.get(gid, req.session.userId) : undefined;
      if (!m) deny(req, 'group', gid);
      return { group: { id: m.id, name: m.name, organizerId: m.organizer_id }, role: m.role, isOrganizer: m.role === 'organizer' };
    },

    organizer(req, gid) {
      const m = this.member(req, gid);
      if (!m.isOrganizer) { secEvent(logger, req, 'access_denied', { what: 'organizer_action', id: gid }); throw new Forbidden(); }
      return m;
    },

    /** Expense the user can see (member of its group). */
    expense(req, eid) {
      const e = typeof eid === 'string' ? expenseStmt.get(eid) : undefined;
      if (!e) deny(req, 'expense', eid);
      const m = membershipStmt.get(e.group_id, req.session.userId);
      if (!m) deny(req, 'expense', eid);
      return { expense: e, isOrganizer: m.role === 'organizer' };
    },

    /** FR-09 / FR-10: only the creator or the organizer may edit or delete. */
    expenseForChange(req, eid) {
      const r = this.expense(req, eid);
      if (r.expense.created_by !== req.session.userId && !r.isOrganizer) {
        secEvent(logger, req, 'access_denied', { what: 'expense_change', id: eid });
        throw new Forbidden();
      }
      return r;
    },

    /** FR-22: a settlement may be deleted by its recorder, its recipient or the organizer. */
    settlementForDelete(req, sid) {
      const s = typeof sid === 'string' ? settlementStmt.get(sid) : undefined;
      if (!s) deny(req, 'settlement', sid);
      const m = membershipStmt.get(s.group_id, req.session.userId);
      if (!m) deny(req, 'settlement', sid);
      const uid = req.session.userId;
      if (s.recorded_by !== uid && s.to_user !== uid && m.role !== 'organizer') {
        secEvent(logger, req, 'access_denied', { what: 'settlement_delete', id: sid });
        throw new Forbidden();
      }
      return s;
    },
  };
}
