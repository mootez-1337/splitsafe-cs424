// Unit tests for splitting and balance logic (NFR-16, NFR-17, FR-08, FR-11, FR-25, FR-26).
import { describe, it, expect } from 'vitest';
import { parseAmountToCents, formatCents, splitEqually, computeBalances, suggestTransfers, balanceBreakdown } from '../src/money.js';

describe('parseAmountToCents', () => {
  it.each([['10', 1000], ['10.5', 1050], ['10.05', 1005], ['0.01', 1], [' 7.25 ', 725], ['1000000.00', 100000000]])('%s -> %d', (s, c) => {
    expect(parseAmountToCents(s)).toBe(c);
  });
  it.each(['', 'abc', '1.234', '-5', '1e3', '1,50', '10.', '.5', '12345678', '0x10'])('rejects %j', (s) => {
    expect(parseAmountToCents(s)).toBeNull();
  });
  it('rejects non-strings', () => expect(parseAmountToCents(12)).toBeNull());
});

describe('formatCents', () => {
  it('formats with two decimals', () => {
    expect(formatCents(0)).toBe('0.00');
    expect(formatCents(5)).toBe('0.05');
    expect(formatCents(123456)).toBe('1234.56');
    expect(formatCents(-1050)).toBe('-10.50');
  });
});

describe('splitEqually (largest remainder)', () => {
  it('10.00 between 3 sums exactly to the total', () => {
    const s = splitEqually(1000, ['a', 'b', 'c']);
    expect(s.map((x) => x.shareCents)).toEqual([334, 333, 333]);
    expect(s.reduce((a, x) => a + x.shareCents, 0)).toBe(1000);
  });
  it('shares always sum to the total and differ by at most one cent', () => {
    for (let total = 1; total <= 2000; total += 7) {
      for (let n = 1; n <= 12; n++) {
        const ids = Array.from({ length: n }, (_, i) => `u${i}`);
        const shares = splitEqually(total, ids).map((x) => x.shareCents);
        expect(shares.reduce((a, b) => a + b, 0)).toBe(total);
        expect(Math.max(...shares) - Math.min(...shares)).toBeLessThanOrEqual(1);
      }
    }
  });
  it('rejects invalid input', () => {
    expect(() => splitEqually(0, ['a'])).toThrow();
    expect(() => splitEqually(10.5, ['a'])).toThrow();
    expect(() => splitEqually(100, [])).toThrow();
    expect(() => splitEqually(100, ['a', 'a'])).toThrow();
  });
});

describe('computeBalances', () => {
  const expenses = [
    { payerId: 'a', amountCents: 3000, shares: [{ userId: 'a', shareCents: 1000 }, { userId: 'b', shareCents: 1000 }, { userId: 'c', shareCents: 1000 }] },
  ];
  it('payer is owed, participants owe, total is zero', () => {
    const b = computeBalances(['a', 'b', 'c'], expenses, []);
    expect([...b.values()]).toEqual([2000, -1000, -1000]);
    expect([...b.values()].reduce((x, y) => x + y, 0)).toBe(0);
  });
  it('settlement payments move balances back towards zero (FR-11)', () => {
    const b = computeBalances(['a', 'b', 'c'], expenses, [{ fromUser: 'b', toUser: 'a', amountCents: 1000 }]);
    expect(b.get('a')).toBe(1000);
    expect(b.get('b')).toBe(0);
  });
  it('includes people only present in expenses', () => {
    const b = computeBalances([], expenses, []);
    expect(b.get('c')).toBe(-1000);
  });
});

describe('suggestTransfers (FR-25)', () => {
  it('settles everyone in at most n-1 transfers', () => {
    const bal = new Map([['a', 5000], ['b', -2000], ['c', -2000], ['d', -1000]]);
    const t = suggestTransfers(bal);
    expect(t.length).toBeLessThanOrEqual(3);
    const after = new Map(bal);
    for (const x of t) { after.set(x.from, after.get(x.from) + x.amountCents); after.set(x.to, after.get(x.to) - x.amountCents); }
    expect([...after.values()].every((v) => v === 0)).toBe(true);
  });
  it('returns nothing when everyone is settled', () => {
    expect(suggestTransfers(new Map([['a', 0], ['b', 0]]))).toEqual([]);
  });
  it('handles several creditors and debtors', () => {
    const bal = new Map([['a', 700], ['b', 300], ['c', -400], ['d', -600]]);
    const t = suggestTransfers(bal);
    expect(t.reduce((s, x) => s + x.amountCents, 0)).toBe(1000);
    expect(t.length).toBeLessThanOrEqual(3);
  });
});

describe('balanceBreakdown (FR-26)', () => {
  it('lists every contributing share and settlement and adds up to the balance', () => {
    const expenses = [
      { id: 'e1', description: 'Rent', date: '2026-11-01', payerId: 'a', amountCents: 3000, shares: [{ userId: 'a', shareCents: 1500 }, { userId: 'b', shareCents: 1500 }] },
      { id: 'e2', description: 'Food', date: '2026-11-02', payerId: 'b', amountCents: 1000, shares: [{ userId: 'b', shareCents: 1000 }] },
    ];
    const settlements = [{ id: 's1', fromUser: 'b', toUser: 'a', amountCents: 500, date: '2026-11-03' }];
    const a = balanceBreakdown('a', expenses, settlements);
    expect(a.lines.map((l) => l.effectCents)).toEqual([1500, -500]);
    expect(a.totalCents).toBe(computeBalances(['a', 'b'], expenses, settlements).get('a'));
    const b = balanceBreakdown('b', expenses, settlements);
    expect(b.lines.map((l) => l.label)).toEqual(['Rent', 'Food', 'Payment made']);
    expect(b.totalCents).toBe(-1000);
  });
});
