// Group, expense, settlement, invitation and membership routes.
// Every handler resolves IDs through authz (deny by default, FR-17) and parses input through a zod
// allow-list schema (FR-21, NFR-27). creator/group/timestamps always come from session + route.
import { Router } from 'express';
import fs from 'node:fs';
import path from 'node:path';
import multer from 'multer';
import { requireAuth, NotFound } from '../authz.js';
import { schemas, parse } from '../validation.js';
import { splitEqually, formatCents, suggestTransfers, balanceBreakdown } from '../money.js';
import { csrfCheck, newToken, sha256, csvCell } from '../security.js';
import { secEvent } from '../logger.js';
import { tx } from '../db/index.js';
import { LIMITS } from '../config.js';

// Receipt upload: memory only until validated; type checked by magic bytes, not by the client's claim.
const MAGIC = [
  { type: 'image/png', ext: 'png', bytes: [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a] },
  { type: 'image/jpeg', ext: 'jpg', bytes: [0xff, 0xd8, 0xff] },
];
export function sniffImage(buf) {
  return MAGIC.find((m) => buf.length >= m.bytes.length && m.bytes.every((b, i) => buf[i] === b)) || null;
}

export function groupRoutes({ db, repo, authz, logger, mailer, config, authLimiter }) {
  const r = Router();
  const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: LIMITS.receiptMaxBytes, files: 1, fields: 60 } });
  const receiptUpload = (req, res, next) =>
    upload.single('receipt')(req, res, (err) => {
      if (!err) return next();
      res.status(400).render('message', { title: 'Upload rejected', message: 'The receipt must be a PNG or JPEG image of at most 2 MB.' });
    });

  /** Validate and store an uploaded receipt; returns { file, type } or throws a user-facing error. */
  function saveReceipt(file) {
    if (!file) return null;
    const kind = sniffImage(file.buffer);
    if (!kind) { const e = new Error('The receipt must be a PNG or JPEG image of at most 2 MB.'); e.userFacing = true; throw e; }
    fs.mkdirSync(config.uploadDir, { recursive: true, mode: 0o700 });
    const name = `${repo.uuid()}.${kind.ext}`; // server-chosen name; the client's filename is never used
    fs.writeFileSync(path.join(config.uploadDir, name), file.buffer, { mode: 0o600 });
    return { file: name, type: kind.type };
  }
  const removeReceipt = (name) => { if (name) fs.rm(path.join(config.uploadDir, name), { force: true }, () => {}); };

  const names = (gid) => new Map(db.prepare(
    'SELECT u.id, u.display_name FROM memberships m JOIN users u ON u.id = m.user_id WHERE m.group_id = ?').all(gid)
    .map((u) => [u.id, u.display_name]));

  // ---------- FR-14 dashboard
  r.get('/', requireAuth, (req, res) => {
    const groups = repo.userGroups(req.session.userId);
    const total = groups.reduce((a, g) => a + g.balanceCents, 0);
    res.render('dashboard', { title: 'My groups', groups, total, formatCents });
  });

  // ---------- FR-03 create group
  r.get('/groups/new', requireAuth, (req, res) => res.render('group-new', { title: 'New group', errors: [] }));
  r.post('/groups', requireAuth, (req, res) => {
    const { data, errors } = parse(schemas.group, req.body);
    if (errors) return res.status(400).render('group-new', { title: 'New group', errors });
    if (repo.groupCount(req.session.userId) >= LIMITS.maxGroupsPerUser) {
      return res.status(400).render('group-new', { title: 'New group', errors: ['You are already in 50 groups.'] });
    }
    const gid = repo.uuid();
    tx(db, () => {
      db.prepare('INSERT INTO groups (id, name, organizer_id, created_at) VALUES (?, ?, ?, ?)').run(gid, data.name, req.session.userId, Date.now());
      db.prepare("INSERT INTO memberships (group_id, user_id, role, joined_at) VALUES (?, ?, 'organizer', ?)").run(gid, req.session.userId, Date.now());
      repo.audit(gid, req.session.userId, 'group_created', gid, null, { name: data.name });
    });
    res.redirect(`/groups/${gid}`);
  });

  // ---------- group page: FR-12, FR-13, FR-25, NFR-03
  r.get('/groups/:gid', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    const gid = m.group.id;
    const { expenses, settlements } = repo.groupMoney(gid);
    const balances = repo.groupBalances(gid);
    const who = names(gid);
    const members = repo.activeMembers(gid).map((u) => ({ ...u, balanceCents: balances.get(u.id) ?? 0 }));
    const transfers = suggestTransfers(balances).map((t) => ({ ...t, fromName: who.get(t.from), toName: who.get(t.to) }));
    const invitations = m.isOrganizer
      ? db.prepare('SELECT id, kind, email, uses, max_uses, expires_at, revoked_at FROM invitations WHERE group_id = ? ORDER BY created_at DESC').all(gid)
      : [];
    const newInviteLink = req.session.newInviteLink?.gid === gid ? req.session.newInviteLink.url : null;
    delete req.session.newInviteLink;
    res.render('group', {
      title: m.group.name, m, members, expenses, settlements, transfers, invitations, newInviteLink,
      me: req.session.userId, formatCents, who,
    });
  });

  // ---------- FR-07 / FR-08 / FR-21 add expense (with optional receipt)
  function expenseForm(res, gid, extra) {
    res.render('expense-form', { title: extra.expense ? 'Edit expense' : 'Add expense', gid, members: repo.activeMembers(gid), errors: [], formatCents, expense: null, ...extra });
  }

  r.get('/groups/:gid/expenses/new', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    expenseForm(res, m.group.id, { values: { date: new Date().toISOString().slice(0, 10), payerId: req.session.userId } });
  });

  /** Shared validation for create and edit: FR-21. */
  function validateExpense(gid, body) {
    const { data, errors } = parse(schemas.expense, body);
    if (errors) return { errors };
    const active = repo.activeMemberIds(gid);
    if (!active.has(data.payerId) || !data.participants.every((p) => active.has(p))) {
      return { errors: ['The payer and every participant must be current members of the group.'] };
    }
    return { data };
  }

  r.post('/groups/:gid/expenses', requireAuth, receiptUpload, csrfCheck, (req, res, next) => {
    try {
      const m = authz.member(req, req.params.gid);
      const gid = m.group.id;
      const { data, errors } = validateExpense(gid, req.body);
      if (errors) return expenseForm(res.status(400), gid, { errors, values: req.body });
      const receipt = saveReceipt(req.file);
      const eid = repo.uuid();
      const now = Date.now();
      const shares = splitEqually(data.amount, data.participants);
      tx(db, () => {
        db.prepare(`INSERT INTO expenses (id, group_id, description, amount_cents, payer_id, created_by, expense_date,
                    receipt_file, receipt_type, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
          .run(eid, gid, data.description, data.amount, data.payerId, req.session.userId, data.date,
            receipt?.file ?? null, receipt?.type ?? null, now, now);
        const ins = db.prepare('INSERT INTO expense_shares (expense_id, user_id, share_cents) VALUES (?, ?, ?)');
        for (const s of shares) ins.run(eid, s.userId, s.shareCents);
        repo.audit(gid, req.session.userId, 'expense_added', eid, null,
          { description: data.description, amount: formatCents(data.amount), payerId: data.payerId, participants: data.participants });
      });
      const actor = repo.userById(req.session.userId).display_name;
      repo.notify(gid, req.session.userId, `${actor} added "${data.description}" (${formatCents(data.amount)}).`);
      res.redirect(`/groups/${gid}`);
    } catch (e) {
      if (e.userFacing) return res.status(400).render('message', { title: 'Upload rejected', message: e.message });
      next(e);
    }
  });

  // ---------- FR-09 / NFR-05 edit expense (creator or organizer, optimistic version check)
  r.get('/expenses/:eid/edit', requireAuth, (req, res) => {
    const { expense } = authz.expenseForChange(req, req.params.eid);
    const participants = db.prepare('SELECT user_id FROM expense_shares WHERE expense_id = ?').all(expense.id).map((s) => s.user_id);
    expenseForm(res, expense.group_id, {
      expense,
      values: { description: expense.description, amount: formatCents(expense.amount_cents), payerId: expense.payer_id, participants, date: expense.expense_date },
    });
  });

  r.post('/expenses/:eid', requireAuth, receiptUpload, csrfCheck, (req, res, next) => {
    try {
      const { expense } = authz.expenseForChange(req, req.params.eid);
      const gid = expense.group_id;
      const ver = parse(schemas.expenseVersion, req.body);
      const { data, errors } = validateExpense(gid, req.body);
      if (errors || ver.errors) return expenseForm(res.status(400), gid, { expense, errors: errors || ver.errors, values: req.body });
      const receipt = saveReceipt(req.file);
      const oldShares = db.prepare('SELECT user_id FROM expense_shares WHERE expense_id = ?').all(expense.id).map((s) => s.user_id);
      const shares = splitEqually(data.amount, data.participants);
      const ok = tx(db, () => {
        const res1 = db.prepare(`UPDATE expenses SET description = ?, amount_cents = ?, payer_id = ?, expense_date = ?,
                                 receipt_file = COALESCE(?, receipt_file), receipt_type = COALESCE(?, receipt_type),
                                 version = version + 1, updated_at = ? WHERE id = ? AND version = ?`)
          .run(data.description, data.amount, data.payerId, data.date, receipt?.file ?? null, receipt?.type ?? null,
            Date.now(), expense.id, ver.data.version);
        if (res1.changes === 0) return false;
        db.prepare('DELETE FROM expense_shares WHERE expense_id = ?').run(expense.id);
        const ins = db.prepare('INSERT INTO expense_shares (expense_id, user_id, share_cents) VALUES (?, ?, ?)');
        for (const s of shares) ins.run(expense.id, s.userId, s.shareCents);
        repo.audit(gid, req.session.userId, 'expense_edited', expense.id,
          { description: expense.description, amount: formatCents(expense.amount_cents), payerId: expense.payer_id, participants: oldShares },
          { description: data.description, amount: formatCents(data.amount), payerId: data.payerId, participants: data.participants });
        return true;
      });
      if (!ok) {
        if (receipt) removeReceipt(receipt.file);
        return res.status(409).render('message', { title: 'Edit conflict', message: 'Someone else changed this expense while you were editing it. Reload it and try again.' });
      }
      if (receipt && expense.receipt_file) removeReceipt(expense.receipt_file);
      const actor = repo.userById(req.session.userId).display_name;
      repo.notify(gid, req.session.userId,
        `${actor} edited "${expense.description}": ${formatCents(expense.amount_cents)} -> ${formatCents(data.amount)}.`);
      res.redirect(`/groups/${gid}`);
    } catch (e) {
      if (e.userFacing) return res.status(400).render('message', { title: 'Upload rejected', message: e.message });
      next(e);
    }
  });

  // ---------- FR-10 delete expense
  r.post('/expenses/:eid/delete', requireAuth, (req, res) => {
    const { expense } = authz.expenseForChange(req, req.params.eid);
    const gid = expense.group_id;
    const ver = parse(schemas.expenseVersion, req.body);
    const involved = [expense.payer_id, ...db.prepare('SELECT user_id FROM expense_shares WHERE expense_id = ?').all(expense.id).map((s) => s.user_id)];
    const active = repo.activeMemberIds(gid);
    if (!involved.every((u) => active.has(u))) {
      return res.status(400).render('message', { title: 'Cannot delete', message: 'This expense involves a former member and can no longer be deleted.' });
    }
    const ok = !ver.errors && tx(db, () => {
      const res1 = db.prepare('DELETE FROM expenses WHERE id = ? AND version = ?').run(expense.id, ver.data.version);
      if (res1.changes === 0) return false;
      repo.audit(gid, req.session.userId, 'expense_deleted', expense.id,
        { description: expense.description, amount: formatCents(expense.amount_cents), payerId: expense.payer_id }, null);
      return true;
    });
    if (!ok) return res.status(409).render('message', { title: 'Edit conflict', message: 'This expense was changed by someone else. Reload and try again.' });
    removeReceipt(expense.receipt_file);
    const actor = repo.userById(req.session.userId).display_name;
    repo.notify(gid, req.session.userId, `${actor} deleted "${expense.description}" (${formatCents(expense.amount_cents)}).`);
    res.redirect(`/groups/${gid}`);
  });

  // receipt download: members of the expense's group only
  r.get('/expenses/:eid/receipt', requireAuth, (req, res) => {
    const { expense } = authz.expense(req, req.params.eid);
    if (!expense.receipt_file) throw new NotFound();
    res.set('Content-Type', expense.receipt_type);
    res.set('Content-Disposition', 'inline; filename="receipt"');
    res.set('Cache-Control', 'private, no-store');
    res.sendFile(path.join(config.uploadDir, path.basename(expense.receipt_file)));
  });

  // ---------- FR-22 settlements
  r.post('/groups/:gid/settlements', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    const gid = m.group.id;
    const { data, errors } = parse(schemas.settlement, req.body);
    const me = req.session.userId;
    const active = repo.activeMemberIds(gid);
    const errs = errors || (data.otherUserId === me ? ['Choose another member.'] : !active.has(data.otherUserId) ? ['That person is not a member of this group.'] : null);
    if (errs) return res.status(400).render('message', { title: 'Payment not recorded', message: errs.join(' ') });
    const [from, to] = data.direction === 'paid' ? [me, data.otherUserId] : [data.otherUserId, me];
    const sid = repo.uuid();
    tx(db, () => {
      db.prepare('INSERT INTO settlements (id, group_id, from_user, to_user, amount_cents, recorded_by, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)')
        .run(sid, gid, from, to, data.amount, me, Date.now());
      repo.audit(gid, me, 'settlement_added', sid, null, { from, to, amount: formatCents(data.amount) });
    });
    const who = names(gid);
    repo.notify(gid, me, `${who.get(me)} recorded that ${who.get(from)} paid ${who.get(to)} ${formatCents(data.amount)}.`);
    res.redirect(`/groups/${gid}`);
  });

  r.post('/settlements/:sid/delete', requireAuth, (req, res) => {
    const s = authz.settlementForDelete(req, req.params.sid);
    tx(db, () => {
      db.prepare('DELETE FROM settlements WHERE id = ?').run(s.id);
      repo.audit(s.group_id, req.session.userId, 'settlement_deleted', s.id, { from: s.from_user, to: s.to_user, amount: formatCents(s.amount_cents) }, null);
    });
    const who = names(s.group_id);
    repo.notify(s.group_id, req.session.userId, `${who.get(req.session.userId)} deleted the payment ${who.get(s.from_user)} -> ${who.get(s.to_user)} (${formatCents(s.amount_cents)}).`);
    res.redirect(`/groups/${s.group_id}`);
  });

  // ---------- FR-04 invitations (organizer only)
  r.post('/groups/:gid/invitations', requireAuth, (req, res) => {
    const m = authz.organizer(req, req.params.gid);
    const gid = m.group.id;
    const { data, errors } = parse(schemas.invitation, req.body);
    if (errors || (data.kind === 'email' && !data.email)) {
      return res.status(400).render('message', { title: 'Invitation not created', message: 'Enter a valid email address for an email invitation.' });
    }
    const { token, tokenHash } = newToken(32);
    const iid = repo.uuid();
    db.prepare(`INSERT INTO invitations (id, group_id, token_hash, kind, email, max_uses, created_by, expires_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`)
      .run(iid, gid, tokenHash, data.kind, data.kind === 'email' ? data.email : null,
        data.kind === 'email' ? 1 : LIMITS.linkInviteMaxUses, req.session.userId, Date.now() + LIMITS.inviteMs, Date.now());
    repo.audit(gid, req.session.userId, 'invitation_created', iid, null, { kind: data.kind, email: data.kind === 'email' ? data.email : null });
    const url = `${config.baseUrl}/invite/${token}`;
    if (data.kind === 'email') {
      mailer.send(data.email, `SplitSafe: invitation to ${m.group.name}`, `You have been invited to the group "${m.group.name}". Open this link within 7 days:\n${url}`);
    } else {
      req.session.newInviteLink = { gid, url }; // shown once; only the hash is stored
    }
    res.redirect(`/groups/${gid}`);
  });

  r.post('/groups/:gid/invitations/:iid/revoke', requireAuth, (req, res) => {
    const m = authz.organizer(req, req.params.gid);
    const inv = db.prepare('SELECT id FROM invitations WHERE id = ? AND group_id = ?').get(req.params.iid, m.group.id);
    if (!inv) throw new NotFound();
    db.prepare('UPDATE invitations SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL').run(Date.now(), inv.id);
    repo.audit(m.group.id, req.session.userId, 'invitation_revoked', inv.id);
    res.redirect(`/groups/${m.group.id}`);
  });

  // ---------- FR-05 / FR-06 accept an invitation
  function findInvitation(token) {
    if (typeof token !== 'string' || token.length > 100) return null;
    const inv = db.prepare('SELECT i.*, g.name AS group_name FROM invitations i JOIN groups g ON g.id = i.group_id WHERE token_hash = ?').get(sha256(token));
    if (!inv || inv.revoked_at || inv.expires_at < Date.now() || inv.uses >= inv.max_uses) return null;
    return inv;
  }
  const badInvite = (res) => res.status(404).render('message', { title: 'Invitation not valid', message: 'This invitation is invalid, expired, revoked or already used. Ask the organizer for a new one.' });

  r.get('/invite/:token', (req, res) => {
    if (!req.session.userId) {
      req.session.returnTo = `/invite/${req.params.token}`;
      return res.render('invite-anon', { title: 'You have been invited' }); // FR-06
    }
    const inv = findInvitation(req.params.token);
    if (!inv) return badInvite(res);
    res.render('invite', { title: 'Join group', groupName: inv.group_name, token: req.params.token });
  });

  r.post('/invite/:token', requireAuth, authLimiter, (req, res) => {
    const inv = findInvitation(req.params.token);
    if (!inv) return badInvite(res);
    const user = repo.userById(req.session.userId);
    if (inv.kind === 'email' && inv.email.toLowerCase() !== user.email.toLowerCase()) {
      secEvent(logger, req, 'invitation_wrong_account', { invitationId: inv.id });
      return badInvite(res);
    }
    const existing = db.prepare('SELECT left_at FROM memberships WHERE group_id = ? AND user_id = ?').get(inv.group_id, user.id);
    if (existing && existing.left_at === null) return res.redirect(`/groups/${inv.group_id}`);
    if (repo.memberCount(inv.group_id) >= LIMITS.maxMembersPerGroup) return res.status(400).render('message', { title: 'Group is full', message: 'This group already has 50 members.' });
    if (repo.groupCount(user.id) >= LIMITS.maxGroupsPerUser) return res.status(400).render('message', { title: 'Too many groups', message: 'You are already in 50 groups.' });
    tx(db, () => {
      if (existing) db.prepare("UPDATE memberships SET left_at = NULL, role = 'member', joined_at = ? WHERE group_id = ? AND user_id = ?").run(Date.now(), inv.group_id, user.id);
      else db.prepare("INSERT INTO memberships (group_id, user_id, role, joined_at) VALUES (?, ?, 'member', ?)").run(inv.group_id, user.id, Date.now());
      db.prepare('UPDATE invitations SET uses = uses + 1 WHERE id = ?').run(inv.id);
      repo.audit(inv.group_id, user.id, 'member_joined', user.id, null, { invitationId: inv.id });
    });
    secEvent(logger, req, 'invitation_accepted', { groupId: inv.group_id });
    repo.notify(inv.group_id, user.id, `${user.display_name} joined the group.`);
    res.redirect(`/groups/${inv.group_id}`);
  });

  // ---------- FR-15 remove member / FR-16 leave
  r.post('/groups/:gid/members/:uid/remove', requireAuth, (req, res) => {
    const m = authz.organizer(req, req.params.gid);
    const gid = m.group.id;
    const target = db.prepare('SELECT role FROM memberships WHERE group_id = ? AND user_id = ? AND left_at IS NULL').get(gid, req.params.uid);
    if (!target) throw new NotFound();
    if (target.role === 'organizer') return res.status(400).render('message', { title: 'Not allowed', message: 'The organizer cannot be removed.' });
    if ((repo.groupBalances(gid).get(req.params.uid) ?? 0) !== 0) {
      return res.status(400).render('message', { title: 'Balance not settled', message: 'A member can only be removed when their balance is zero.' });
    }
    db.prepare('UPDATE memberships SET left_at = ? WHERE group_id = ? AND user_id = ?').run(Date.now(), gid, req.params.uid);
    repo.audit(gid, req.session.userId, 'member_removed', req.params.uid);
    secEvent(logger, req, 'member_removed', { groupId: gid, removedUserId: req.params.uid });
    res.redirect(`/groups/${gid}`);
  });

  r.post('/groups/:gid/leave', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    const gid = m.group.id;
    if (m.isOrganizer && repo.memberCount(gid) > 1) {
      return res.status(400).render('message', { title: 'Not allowed', message: 'The organizer cannot leave while other members remain.' });
    }
    if ((repo.groupBalances(gid).get(req.session.userId) ?? 0) !== 0) {
      return res.status(400).render('message', { title: 'Balance not settled', message: 'You can only leave when your balance is zero.' });
    }
    db.prepare('UPDATE memberships SET left_at = ? WHERE group_id = ? AND user_id = ?').run(Date.now(), gid, req.session.userId);
    repo.audit(gid, req.session.userId, 'member_left', req.session.userId);
    res.redirect('/');
  });

  // ---------- FR-19 audit trail, FR-24 export, FR-26 breakdown
  r.get('/groups/:gid/audit', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    res.render('audit', { title: `Audit trail: ${m.group.name}`, m, entries: repo.auditFor(m.group.id), who: names(m.group.id) });
  });

  r.get('/groups/:gid/export.csv', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    const { expenses, settlements } = repo.groupMoney(m.group.id);
    const who = names(m.group.id);
    const rows = [['type', 'date', 'description', 'amount', 'paid_by', 'paid_to_or_split_between']];
    for (const e of expenses) rows.push(['expense', e.expense_date, e.description, formatCents(e.amount_cents), e.payer_name, e.shares.map((s) => who.get(s.userId)).join('; ')]);
    for (const s of settlements) rows.push(['payment', s.date, '', formatCents(s.amount_cents), s.from_name, s.to_name]);
    secEvent(logger, req, 'data_export', { groupId: m.group.id });
    res.set('Content-Type', 'text/csv; charset=utf-8');
    res.set('Content-Disposition', 'attachment; filename="splitsafe-export.csv"');
    res.send(rows.map((row) => row.map(csvCell).join(',')).join('\r\n'));
  });

  r.get('/groups/:gid/breakdown', requireAuth, (req, res) => {
    const m = authz.member(req, req.params.gid);
    const { expenses, settlements } = repo.groupMoney(m.group.id);
    const b = balanceBreakdown(req.session.userId, expenses, settlements);
    res.render('breakdown', { title: `My balance: ${m.group.name}`, m, b, formatCents });
  });

  // ---------- FR-18 notifications
  r.get('/notifications', requireAuth, (req, res) => {
    res.render('notifications', { title: 'Notifications', items: repo.notificationsFor(req.session.userId) });
  });
  r.post('/notifications/read', requireAuth, (req, res) => {
    db.prepare('UPDATE notifications SET read_at = ? WHERE user_id = ? AND read_at IS NULL').run(Date.now(), req.session.userId);
    res.redirect('/notifications');
  });

  return r;
}
