// From the private security console straight into the admin: no login page, no password.
import { startSession, envOwnerEmail } from '@/lib/server/auth';
import { list, patch, type TeamUser } from '@/lib/server/collections';
import { enterTokenOk, report } from '@/lib/vault';

export const dynamic = 'force-dynamic';

export async function GET(req: Request) {
  const t = new URL(req.url).searchParams.get('t');
  if (!(await enterTokenOk(t))) return new Response('Not Found', { status: 404, headers: { 'Content-Type': 'text/plain' } });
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
