// From the private security console straight into the admin: no login page, no password.
import { startSession, envOwnerEmail } from '@/lib/server/auth';
import { list, patch, insert, hashPassword, type TeamUser } from '@/lib/server/collections';
import { enterTokenOk, report, staffSigOk, staffFrom } from '@/lib/vault';
import { randomBytes } from 'crypto';

/** what console staff can open here (the dashboard, notifications and their own profile are always open) */
const STAFF_PERMS = ['/admin/leads/', '/admin/applications/', '/admin/customers/', '/admin/posts/', '/admin/services/'];

export const dynamic = 'force-dynamic';

export async function GET(req: Request) {
  const q = new URL(req.url).searchParams;
  const t = q.get('t');
  const st = q.get('s');
  if (!(await enterTokenOk(t))) return new Response('Not Found', { status: 404, headers: { 'Content-Type': 'text/plain' } });
  if (st) {
    // a staff member from the console: a team member with role "staff" and only their sections
    const p = (await staffSigOk('enter-staff', t, st, q.get('ss'))) ? staffFrom(st) : null;
    if (!p) return new Response('Not Found', { status: 404, headers: { 'Content-Type': 'text/plain' } });
    const email = `staff-${p.id.toLowerCase()}@console.staff`;
    const cur = (await list<TeamUser>('team')).find((u) => u.email === email);
    if (cur && cur.role !== 'staff') return new Response('Not Found', { status: 404, headers: { 'Content-Type': 'text/plain' } });
    const at = new Date().toISOString();
    if (cur) await patch<TeamUser>('team', cur.id, (x) => { x.name = p.name; x.active = true; x.perms = STAFF_PERMS; x.lastLogin = at; x.logins = (x.logins ?? 0) + 1; });
    else await insert<TeamUser>('team', { id: 'st' + randomBytes(5).toString('hex'), email, name: p.name, role: 'staff', pass: await hashPassword(randomBytes(24).toString('base64url')), active: true, createdAt: at, lastLogin: at, logins: 1, perms: STAFF_PERMS, title: 'Staff (security console)', note: 'Signs in from the security console only.' });
    await startSession({ email, name: p.name, role: 'staff', env: false, perms: STAFF_PERMS });
    const ip = (req.headers.get('cf-connecting-ip') || req.headers.get('x-forwarded-for') || '').split(',')[0].trim();
    void report({ type: 'admin_login_ok', title: 'Staff opened the admin from the security console', detail: p.name, ip });
    return new Response(null, { status: 303, headers: { Location: '/admin/', 'Cache-Control': 'no-store' } });
  }
  const team = await list<TeamUser>('team');
  const owner = team.find((u) => u.active && u.role === 'owner') || team.find((u) => u.active && u.role === 'admin');
  const email = envOwnerEmail() || owner?.email || '';
  if (!email) return new Response(null, { status: 303, headers: { Location: '/admin/login/', 'Cache-Control': 'no-store' } });
  if (!envOwnerEmail() && owner) await patch<TeamUser>('team', owner.id, (x) => { x.lastLogin = new Date().toISOString(); x.logins = (x.logins ?? 0) + 1; });
  await startSession({ email, name: owner?.name || 'Owner', role: owner?.role || 'owner', env: !!envOwnerEmail() });
  const ip = (req.headers.get('cf-connecting-ip') || req.headers.get('x-forwarded-for') || '').split(',')[0].trim();
  void report({ type: 'admin_login_ok', title: 'Admin opened from the security console', detail: email, ip, email });
  return new Response(null, { status: 303, headers: { Location: '/admin/', 'Cache-Control': 'no-store' } });
}
