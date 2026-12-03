// Permission-matrix integration tests: every cell of the D5 role/permission matrix is one test.
// Roles: anonymous, outsider (logged in, not in the group), member, creator (member who created
// expense E / recorded settlement S), organizer. "login" = redirected to /login.
import { describe, it, expect } from 'vitest';
import { makeApp, agentFor, csrfFrom } from './helpers.js';

const today = () => new Date().toISOString().slice(0, 10);

async function multipart(agent, url, fields) {
  let token;
  try { token = await csrfFrom(agent, '/privacy'); } catch { token = await csrfFrom(agent, '/login'); }
  let req = agent.post(url).field('_csrf', token);
  for (const [k, v] of Object.entries(fields)) {
    for (const item of [].concat(v)) req = req.field(k, item);
  }
  return req;
}
async function form(agent, url, body) {
  let token;
  try { token = await csrfFrom(agent, '/privacy'); } catch { token = await csrfFrom(agent, '/login'); }
  return agent.post(url).type('form').send({ _csrf: token, ...body });
}

const ROLES = { anonymous: null, outsider: 'outsider', member: 'member', creator: 'creator', organizer: 'org' };

// action -> { run(ctx, agent, role), expect: { role: status or 'login' } }
export const MATRIX = {
  'View group (expenses, balances, members)': {
    run: (c, a) => a.get(`/groups/${c.G}`),
    expect: { anonymous: 'login', outsider: 404, member: 200, creator: 200, organizer: 200 },
  },
  'Add expense': {
    run: (c, a) => multipart(a, `/groups/${c.G}/expenses`, {
      description: 'Taxi', amount: '12.00', payerId: c.users.member.id, participants: [c.users.member.id, c.users.org.id], date: today(),
    }),
    expect: { anonymous: 'login', outsider: 404, member: 302, creator: 302, organizer: 302 },
  },
  'Edit expense E (created by creator)': {
    run: (c, a) => multipart(a, `/expenses/${c.E}`, {
      description: 'Pizza (edited)', amount: '33.00', payerId: c.users.creator.id,
      participants: [c.users.org.id, c.users.creator.id, c.users.member.id], date: today(), version: '1',
    }),
    expect: { anonymous: 'login', outsider: 404, member: 403, creator: 302, organizer: 302 },
  },
  'Delete expense E': {
    run: (c, a) => form(a, `/expenses/${c.E}/delete`, { version: '1' }),
    expect: { anonymous: 'login', outsider: 404, member: 403, creator: 302, organizer: 302 },
  },
  'View receipt of expense E': {
    run: (c, a) => a.get(`/expenses/${c.E}/receipt`),
    expect: { anonymous: 'login', outsider: 404, member: 200, creator: 200, organizer: 200 },
  },
  'Record settlement payment (own)': {
    run: (c, a, role) => form(a, `/groups/${c.G}/settlements`, {
      direction: 'paid', otherUserId: role === 'organizer' ? c.users.member.id : c.users.org.id, amount: '5.00',
    }),
    expect: { anonymous: 'login', outsider: 404, member: 302, creator: 302, organizer: 302 },
  },
  'Delete settlement S (recorded by creator, paid to organizer)': {
    run: (c, a) => form(a, `/settlements/${c.S}/delete`, {}),
    expect: { anonymous: 'login', outsider: 404, member: 403, creator: 302, organizer: 302 },
  },
  'Create invitation': {
    run: (c, a) => form(a, `/groups/${c.G}/invitations`, { kind: 'link' }),
    expect: { anonymous: 'login', outsider: 404, member: 403, creator: 403, organizer: 302 },
  },
  'Revoke invitation': {
    run: (c, a) => form(a, `/groups/${c.G}/invitations/${c.I}/revoke`, {}),
    expect: { anonymous: 'login', outsider: 404, member: 403, creator: 403, organizer: 302 },
  },
  'Remove a member (zero balance)': {
    run: (c, a) => form(a, `/groups/${c.G}/members/${c.users.extra.id}/remove`, {}),
    expect: { anonymous: 'login', outsider: 404, member: 403, creator: 403, organizer: 302 },
  },
  'View audit trail': {
    run: (c, a) => a.get(`/groups/${c.G}/audit`),
    expect: { anonymous: 'login', outsider: 404, member: 200, creator: 200, organizer: 200 },
  },
  'Export group CSV': {
    run: (c, a) => a.get(`/groups/${c.G}/export.csv`),
    expect: { anonymous: 'login', outsider: 404, member: 200, creator: 200, organizer: 200 },
  },
  'View own balance breakdown': {
    run: (c, a) => a.get(`/groups/${c.G}/breakdown`),
    expect: { anonymous: 'login', outsider: 404, member: 200, creator: 200, organizer: 200 },
  },
  'View own dashboard / personal summary': {
    run: (c, a) => a.get('/'),
    expect: { anonymous: 'login', outsider: 200, member: 200, creator: 200, organizer: 200 },
  },
};

describe('permission matrix (D5 section 3)', () => {
  for (const [action, spec] of Object.entries(MATRIX)) {
    describe(action, () => {
      for (const [role, key] of Object.entries(ROLES)) {
        const want = spec.expect[role];
        it(`${role} -> ${want === 'login' ? 'redirect to login' : want}`, async () => {
          const ctx = await makeApp();
          const agent = await agentFor(ctx, key);
          const res = await spec.run(ctx, agent, role);
          if (want === 'login') {
            expect(res.status).toBe(302);
            expect(res.headers.location).toBe('/login');
          } else {
            expect(res.status).toBe(want);
            if (want === 302) expect(res.headers.location).not.toBe('/login');
          }
        });
      }
    });
  }
});

describe('denied requests change nothing', () => {
  it('a member who is not the creator cannot change expense E', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'member');
    await form(agent, `/expenses/${ctx.E}/delete`, { version: '1' });
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM expenses WHERE id = ?').get(ctx.E).n).toBe(1);
  });
  it('an outsider cannot add an expense to the group', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'outsider');
    await multipart(agent, `/groups/${ctx.G}/expenses`, {
      description: 'x', amount: '1.00', payerId: ctx.users.outsider.id, participants: [ctx.users.outsider.id], date: today(),
    });
    expect(ctx.db.prepare('SELECT COUNT(*) AS n FROM expenses WHERE group_id = ?').get(ctx.G).n).toBe(1);
  });
  it('access denials are logged as security events (NFR-21)', async () => {
    const ctx = await makeApp();
    const agent = await agentFor(ctx, 'outsider');
    await agent.get(`/groups/${ctx.G}`);
    expect(ctx.logs.some((l) => l.event === 'access_denied' && l.what === 'group')).toBe(true);
  });
});
