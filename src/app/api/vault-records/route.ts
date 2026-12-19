// The security console reads the newest records of this website (applications, enquiries, clients, payments)
// to show them in one place. Only the console can call this; the answer is encrypted for the console.
// Documents, messages, notes and card details are never sent.
import { listApplications, listLeads } from '@/lib/server/store';
import { list, type Customer } from '@/lib/server/collections';
import { fromConsole, sealForConsole } from '@/lib/vault';

export const dynamic = 'force-dynamic';

export async function POST(req: Request) {
  const raw = await req.text();
  if (!(await fromConsole(raw, req.headers.get('x-bl-ts'), req.headers.get('x-bl-sig')))) return new Response('Not Found', { status: 404 });
  let b: { kind?: string } = {};
  try { b = JSON.parse(raw); } catch { /* empty */ }
  const take = 200;
  const desc = <T,>(a: T[], k: (x: T) => string) => a.slice().sort((x, y) => (k(y) || '').localeCompare(k(x) || ''));
  let rows: Record<string, unknown>[] = [];
  let total = 0;
  if (b.kind === 'applications' || b.kind === 'payments') {
    const apps = (await listApplications()).filter((a) => !a.archived);
    if (b.kind === 'applications') {
      total = apps.length;
      rows = desc(apps, (a) => a.createdAt).slice(0, take).map((a) => ({ id: a.id, ref: a.ref, name: a.client?.name, email: a.client?.email, phone: a.client?.phone, nationality: a.client?.nationality, service: a.service || a.route, status: a.stageId || 'stage ' + a.stage, step: a.nextStep, assignee: a.assignee, at: a.createdAt, updated: a.updatedAt }));
    } else {
      const pays = apps.flatMap((a) => (a.payments || []).map((p) => ({ id: p.id, ref: a.ref, name: a.client?.name, service: p.label, amount: p.amount, status: p.status, method: p.method, receipt: p.receiptNo, paid: p.paidAt, at: p.createdAt })));
      total = pays.length;
      rows = desc(pays, (p) => p.at).slice(0, take);
    }
  } else if (b.kind === 'enquiries') {
    const leads = await listLeads();
    total = leads.length;
    rows = desc(leads, (l) => l.at).slice(0, take).map((l) => ({ id: l.id, name: l.name, email: l.email, phone: l.phone, service: l.service, source: l.source, status: l.status, message: (l.message || '').slice(0, 300), assignee: l.assignee, at: l.at }));
  } else if (b.kind === 'clients') {
    const cs = await list<Customer>('customers');
    total = cs.length;
    rows = desc(cs, (c) => c.createdAt).slice(0, take).map((c) => ({ id: c.id, name: c.name, email: c.email, phone: c.phone, status: c.active ? 'active' : 'inactive', last: c.lastLogin, at: c.createdAt }));
  } else {
    return new Response(JSON.stringify({ ok: false }), { status: 400 });
  }
  return new Response(JSON.stringify({ ok: true, sealed: await sealForConsole({ kind: b.kind, total, rows }) }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}
