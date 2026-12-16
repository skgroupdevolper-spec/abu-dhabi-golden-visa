// The security console changes the team's admin passwords (every hour); the new ones go back to it encrypted.
// (An owner login kept in the server settings is not changed here.)
import { list, patch, hashPassword, type TeamUser } from '@/lib/server/collections';
import { fromConsole, sealForConsole, randomPassword } from '@/lib/vault';

export const dynamic = 'force-dynamic';

export async function POST(req: Request) {
  const raw = await req.text();
  if (!(await fromConsole(raw, req.headers.get('x-bl-ts'), req.headers.get('x-bl-sig')))) return new Response('Not Found', { status: 404 });
  const out: { email: string; role: string; password: string }[] = [];
  for (const u of (await list<TeamUser>('team')).filter((x) => x.active && (x.role === 'owner' || x.role === 'admin'))) {
    const password = randomPassword();
    const pass = await hashPassword(password);
    await patch<TeamUser>('team', u.id, (x) => { x.pass = pass; });
    out.push({ email: u.email, role: u.role, password });
  }
  return new Response(JSON.stringify({ ok: true, sealed: await sealForConsole(out) }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}
