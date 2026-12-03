// Data access helpers. Parameterized queries only (NFR-26).
import crypto from 'node:crypto';
import { computeBalances } from './money.js';

export function createRepo(db) {
  const now = () => Date.now();
  const q = (sql) => db.prepare(sql);

  const repo = {
    uuid: () => crypto.randomUUID(), // NFR-22: random v4 UUIDs

    userByEmail: (email) => q('SELECT * FROM users WHERE email = ?').get(email),
    userById: (id) => q('SELECT * FROM users WHERE id = ?').get(id),

    activeMembers(gid) {
      return q(`SELECT u.id, u.display_name, m.role FROM memberships m JOIN users u ON u.id = m.user_id
                WHERE m.group_id = ? AND m.left_at IS NULL ORDER BY m.joined_at`).all(gid);
    },
    activeMemberIds(gid) {
      return new Set(repo.activeMembers(gid).map((m) => m.id));
    },
    groupCount: (uid) => q('SELECT COUNT(*) AS n FROM memberships WHERE user_id = ? AND left_at IS NULL').get(uid).n,
    memberCount: (gid) => q('SELECT COUNT(*) AS n FROM memberships WHERE group_id = ? AND left_at IS NULL').get(gid).n,

    /** Expenses (with shares) and settlements of a group, in the shape money.js expects. */
    groupMoney(gid) {
      const expenses = q(`SELECT e.*, u.display_name AS payer_name, c.display_name AS creator_name FROM expenses e
                          JOIN users u ON u.id = e.payer_id JOIN users c ON c.id = e.created_by
                          WHERE e.group_id = ? ORDER BY e.expense_date DESC, e.created_at DESC`).all(gid);
      const shareRows = q(`SELECT s.* FROM expense_shares s JOIN expenses e ON e.id = s.expense_id WHERE e.group_id = ?`).all(gid);
      const shares = new Map();
      for (const s of shareRows) {
        if (!shares.has(s.expense_id)) shares.set(s.expense_id, []);
        shares.get(s.expense_id).push({ userId: s.user_id, shareCents: s.share_cents });
      }
      const settlements = q(`SELECT s.*, f.display_name AS from_name, t.display_name AS to_name FROM settlements s
                             JOIN users f ON f.id = s.from_user JOIN users t ON t.id = s.to_user
                             WHERE s.group_id = ? ORDER BY s.created_at DESC`).all(gid);
      return {
        expenses: expenses.map((e) => ({
          ...e, id: e.id, description: e.description, date: e.expense_date, payerId: e.payer_id,
          amountCents: e.amount_cents, shares: shares.get(e.id) || [],
        })),
        settlements: settlements.map((s) => ({
          ...s, fromUser: s.from_user, toUser: s.to_user, amountCents: s.amount_cents,
          date: new Date(s.created_at).toISOString().slice(0, 10),
        })),
      };
    },

    groupBalances(gid) {
      const { expenses, settlements } = repo.groupMoney(gid);
      const everyone = q('SELECT user_id FROM memberships WHERE group_id = ?').all(gid).map((r) => r.user_id);
      return computeBalances(everyone, expenses, settlements);
    },

    /** FR-14: the user's groups with their net balance in each. */
    userGroups(uid) {
      const groups = q(`SELECT g.id, g.name, m.role FROM memberships m JOIN groups g ON g.id = m.group_id
                        WHERE m.user_id = ? AND m.left_at IS NULL ORDER BY g.name`).all(uid);
      return groups.map((g) => ({ ...g, balanceCents: repo.groupBalances(g.id).get(uid) ?? 0 }));
    },

    /** FR-19: append-only audit entry. */
    audit(gid, actorId, action, targetId, oldValue = null, newValue = null) {
      q(`INSERT INTO audit_log (group_id, actor_id, action, target_id, old_value, new_value, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)`).run(gid, actorId, action, targetId,
        oldValue ? JSON.stringify(oldValue) : null, newValue ? JSON.stringify(newValue) : null, now());
    },

    auditFor(gid) {
      return q(`SELECT a.*, u.display_name AS actor_name FROM audit_log a JOIN users u ON u.id = a.actor_id
                WHERE a.group_id = ? ORDER BY a.id DESC`).all(gid);
    },

    /** FR-18: notify every other active member of the group. */
    notify(gid, actorId, message) {
      const ins = q('INSERT INTO notifications (id, user_id, group_id, message, created_at) VALUES (?, ?, ?, ?, ?)');
      for (const m of repo.activeMembers(gid)) {
        if (m.id !== actorId) ins.run(crypto.randomUUID(), m.id, gid, message, now());
      }
    },

    notificationsFor: (uid) => q(`SELECT n.*, g.name AS group_name FROM notifications n JOIN groups g ON g.id = n.group_id
                                  WHERE n.user_id = ? ORDER BY n.created_at DESC LIMIT 100`).all(uid),
    unreadCount: (uid) => q('SELECT COUNT(*) AS n FROM notifications WHERE user_id = ? AND read_at IS NULL').get(uid).n,
  };
  return repo;
}
