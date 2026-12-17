// The security console changes the team's admin passwords (every hour); the new ones go back to it encrypted.
// (An owner login kept in the server settings is not changed here.)
import { list, patch, hashPassword, type TeamUser } from '@/lib/server/collections';
import { newEpoch } from '@/lib/server/auth';
import { fromConsole, sealForConsole, randomPassword } from '@/lib/vault';

export const dynamic = 'force-dynamic';

export async function POST(req: Request) {
  const raw = await req.text();
  if (!(await fromConsole(raw, req.headers.get('x-bl-ts'), req.headers.get('x-bl-sig')))) return new Response('Not Found', { status: 404 });
  let body: { set?: { email?: string; password?: string } } = {};
  try { body = JSON.parse(raw); } catch { /* empty */ }
  const own = body.set && body.set.email && String(body.set.password || '').length >= 10 ? body.set : null;
  const out: { email: string; role: string; password: string }[] = [];
  for (const u of (await list<TeamUser>('team')).filter((x) => x.active && (x.role === 'owner' || x.role === 'admin') && (!own || x.email.toLowerCase() === String(own.email).toLowerCase()))) {
    const password = own ? String(own.password) : randomPassword();
    const pass = await hashPassword(password);
    await patch<TeamUser>('team', u.id, (x) => { x.pass = pass; });
    out.push({ email: u.email, role: u.role, password });
  }
  await newEpoch(randomPassword()); // every open admin is signed out now
  return new Response(JSON.stringify({ ok: true, sealed: await sealForConsole(out) }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}
