// Tells an open admin page whether its login is still valid (it ends when the password is changed).
import { currentAdmin } from '@/lib/server/auth';

export const dynamic = 'force-dynamic';

export async function GET() {
  const a = await currentAdmin();
  return new Response(JSON.stringify({ ok: !!a }), { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } });
}
