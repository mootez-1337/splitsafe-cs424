// Money and balance logic (FR-08, FR-11, FR-13, FR-25, FR-26, NFR-03, NFR-16).
// All amounts are integer cents: no floating-point arithmetic touches money.

/** Parse a user-entered amount like "12.5" or "12.50" into cents. Returns null if invalid. */
export function parseAmountToCents(input) {
  if (typeof input !== 'string') return null;
  const s = input.trim();
  if (!/^\d{1,7}(\.\d{1,2})?$/.test(s)) return null;
  const [whole, frac = ''] = s.split('.');
  return Number(whole) * 100 + Number(frac.padEnd(2, '0'));
}

/** Format cents as "12.34" (NFR-03: two decimals). */
export function formatCents(cents) {
  const sign = cents < 0 ? '-' : '';
  const abs = Math.abs(cents);
  return `${sign}${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, '0')}`;
}

/**
 * Split total equally among participants (FR-08). Largest-remainder method (NFR-16):
 * every participant gets floor(total/n); the remaining cents go one each to the first
 * participants in the given order, so the shares always sum exactly to the total.
 */
export function splitEqually(totalCents, participantIds) {
  if (!Number.isInteger(totalCents) || totalCents <= 0) throw new Error('total must be a positive integer');
  if (!participantIds.length) throw new Error('at least one participant');
  if (new Set(participantIds).size !== participantIds.length) throw new Error('duplicate participant');
  const n = participantIds.length;
  const base = Math.floor(totalCents / n);
  let remainder = totalCents - base * n;
  return participantIds.map((id) => {
    const extra = remainder > 0 ? 1 : 0;
    remainder -= extra;
    return { userId: id, shareCents: base + extra };
  });
}

/**
 * Net balance per member (FR-11, FR-13). Positive = the group owes them; negative = they owe.
 * expenses: [{ payerId, amountCents, shares: [{ userId, shareCents }] }]
 * settlements: [{ fromUser, toUser, amountCents }]  (fromUser paid toUser)
 */
export function computeBalances(memberIds, expenses, settlements) {
  const bal = new Map(memberIds.map((id) => [id, 0]));
  const add = (id, v) => bal.set(id, (bal.get(id) ?? 0) + v);
  for (const e of expenses) {
    add(e.payerId, e.amountCents);
    for (const s of e.shares) add(s.userId, -s.shareCents);
  }
  for (const s of settlements) {
    add(s.fromUser, s.amountCents);
    add(s.toUser, -s.amountCents);
  }
  return bal;
}

/**
 * Suggested settle-up transfers (FR-25): greedily match the largest debtor with the largest
 * creditor. Each step settles at least one person, so there are at most (non-zero members - 1) transfers.
 */
export function suggestTransfers(balances) {
  const debtors = [];
  const creditors = [];
  for (const [id, v] of balances) {
    if (v < 0) debtors.push({ id, amt: -v });
    else if (v > 0) creditors.push({ id, amt: v });
  }
  const byAmt = (a, b) => b.amt - a.amt || (a.id < b.id ? -1 : 1);
  debtors.sort(byAmt);
  creditors.sort(byAmt);
  const transfers = [];
  let i = 0;
  let j = 0;
  while (i < debtors.length && j < creditors.length) {
    const pay = Math.min(debtors[i].amt, creditors[j].amt);
    transfers.push({ from: debtors[i].id, to: creditors[j].id, amountCents: pay });
    debtors[i].amt -= pay;
    creditors[j].amt -= pay;
    if (debtors[i].amt === 0) i++;
    if (creditors[j].amt === 0) j++;
  }
  return transfers;
}

/** Breakdown of one member's balance (FR-26): every share and settlement that contributes. */
export function balanceBreakdown(userId, expenses, settlements) {
  const lines = [];
  for (const e of expenses) {
    const share = e.shares.find((s) => s.userId === userId);
    const paid = e.payerId === userId ? e.amountCents : 0;
    const owed = share ? share.shareCents : 0;
    if (paid || owed) lines.push({ kind: 'expense', id: e.id, label: e.description, date: e.date, effectCents: paid - owed });
  }
  for (const s of settlements) {
    if (s.fromUser === userId) lines.push({ kind: 'settlement', id: s.id, label: 'Payment made', date: s.date, effectCents: s.amountCents });
    if (s.toUser === userId) lines.push({ kind: 'settlement', id: s.id, label: 'Payment received', date: s.date, effectCents: -s.amountCents });
  }
  const total = lines.reduce((a, l) => a + l.effectCents, 0);
  return { lines, totalCents: total };
}
