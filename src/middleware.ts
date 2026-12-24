import { NextResponse, type NextRequest } from 'next/server';
import { DEFAULT_LOCALE, isLocale } from '@/lib/i18n';
import { VAULT_COOKIE, vaultOn, gateOk, gateTokenOk, gateCookieValue, hoursFrom, enterToken, staffSig, staffSigOk } from '@/lib/vault';

const PORTAL_HOST = (process.env.PORTAL_HOST || 'app.goldenvisaabudhabi.com').toLowerCase();
const MAIN_HOST = (process.env.MAIN_HOST || PORTAL_HOST.replace(/^app\./, 'www.')).toLowerCase();
// Pages of the client dashboard. Anything else asked on the dashboard address (terms, privacy,
// blog, a service page…) belongs to the main website, so it is sent there.
// Old WordPress files and feeds (except the main /feed/, which goes to the new feed) and spam download links.
const OLD_JUNK = /^\/(wp-(content|includes|admin|json)(\/|$)|wp-[a-z-]+\.php$|xmlrpc\.php$|comments\/feed\/?$|(sites|filedownload\.ashx|fetch\.php|index\.jsp|default\.aspx|ProductPdf)(\/|$))|^\/(?!feed\/?$)[^?]*\/feed\/?$/i;
const PORTAL_PAGES = new Set(['', 'account', 'apply', 'calendar', 'files', 'forgot', 'invoices', 'login', 'orders', 'quotes', 'register', 'requests', 'services', 'statement', 't', 'logout']);

/**
 * English lives at "/" with no prefix, other languages at "/xx/".
 * Internally every page sits under /[locale]/, so unprefixed paths are rewritten to /en/.
 * Requests to the portal host are served the client portal; /admin is the team dashboard.
 */
export async function middleware(req: NextRequest) {
  const url = req.nextUrl.clone();
  const host = (req.headers.get('host') || '').split(':')[0].toLowerCase();
  const { pathname } = url;

  const first = pathname.split('/')[1];

  // One address for Google: the bare domain sends every page to www (both used to answer, so pages were duplicates).
  const bare = MAIN_HOST.replace(/^www\./, '');
  if (host === bare && bare !== MAIN_HOST) {
    return NextResponse.redirect(new URL(`https://${MAIN_HOST}${pathname}${url.search}`), 301);
  }
  // Leftovers of the old WordPress site and of spam links once planted on it: "gone" (410), so Google drops them for good.
  if (OLD_JUNK.test(pathname)) {
    return new NextResponse('Gone', { status: 410, headers: { 'Content-Type': 'text/plain', 'X-Robots-Tag': 'noindex', 'Cache-Control': 'public, max-age=86400' } });
  }
  // Old WordPress search address (/?s=...) shows the home page under one address.
  if (pathname === '/' && url.searchParams.has('s')) return NextResponse.redirect(new URL(`https://${MAIN_HOST}/`), 301);

  // Private admin: opened only from the security console (one-time link -> 12-hour browser pass). For everyone
  // else the admin does not exist (the normal "page not found").
  const hidden = () => NextResponse.rewrite(new URL(`/${DEFAULT_LOCALE}/page-not-found-x/`, req.url));
  if (pathname === '/_vg/' || pathname === '/_vg') {
    const gt = url.searchParams.get('t'), st = url.searchParams.get('s');
    if (!(await gateTokenOk(gt))) return hidden();
    // a staff member from the console: signed in as a limited team member, never as the owner
    if (st && !(await staffSigOk('staff', gt, st, url.searchParams.get('ss')))) return hidden();
    const et = await enterToken();
    const res = NextResponse.redirect(new URL('/api/vault-enter/?t=' + encodeURIComponent(et) + (st ? '&s=' + st + '&ss=' + (await staffSig('enter-staff', et, st)) : ''), req.url), 303);
    const GH = await hoursFrom(new URL(req.url).searchParams);
    res.cookies.set(VAULT_COOKIE, await gateCookieValue(GH), { httpOnly: true, secure: true, sameSite: 'lax', path: '/', maxAge: GH * 3600 });
    res.headers.set('Cache-Control', 'no-store');
    return res;
  }
  if (vaultOn() && first === 'admin' && !(await gateOk(req.cookies.get(VAULT_COOKIE)?.value))) return hidden();

  // Page builder preview (?__pv=1): the dashboard on the portal subdomain shows website pages in its
  // own preview frame (same address, so the frame is allowed and the editor can style it live).
  const pv = host === PORTAL_HOST && url.searchParams.has('__pv') && first !== 'admin';
  const robots = (r: NextResponse) => { if (pv) r.headers.set('X-Robots-Tag', 'noindex, nofollow'); return r; };

  // Customer dashboard subdomain: everything is served from /portal.
  if (host === PORTAL_HOST && !pv) {
    if (first === 'admin') { const h = new Headers(req.headers); h.set('x-admin-path', pathname.endsWith('/') ? pathname : `${pathname}/`); return NextResponse.next({ request: { headers: h } }); }
    if (first === 'portal' || first === 'media' || first === 'chat' || first === 'review') return NextResponse.next();
    if (!PORTAL_PAGES.has(first) && MAIN_HOST !== PORTAL_HOST) {
      const to = new URL(`https://${MAIN_HOST}${pathname}${url.search}`);
      return NextResponse.redirect(to, 308);
    }
    url.pathname = `/portal${pathname}`;
    return NextResponse.rewrite(url);
  }

  // Dashboards have their own pages (no language prefix). The admin path is passed on for section permissions.
  if (first === 'admin') { const h = new Headers(req.headers); h.set('x-admin-path', pathname.endsWith('/') ? pathname : `${pathname}/`); return NextResponse.next({ request: { headers: h } }); }
  if (first === 'portal' || first === 'chat' || first === 'review') return NextResponse.next();

  // /en/... is never public: send it to the unprefixed address.
  if (first === DEFAULT_LOCALE) {
    url.pathname = pathname.slice(DEFAULT_LOCALE.length + 1) || '/';
    return NextResponse.redirect(url, 308);
  }

  if (isLocale(first)) { const h = new Headers(req.headers); h.set('x-path', pathname); return robots(NextResponse.next({ request: { headers: h } })); }

  url.pathname = `/${DEFAULT_LOCALE}${pathname}`;
  return robots(NextResponse.rewrite(url));
}

export const config = {
  // Skip Next internals, the API, metadata routes and any file with an extension.
  matcher: ['/((?!_next|api|sitemap\\.xml|robots\\.txt|icon\\.png|favicon\\.ico|.*\\.[a-zA-Z0-9]+$).*)', '/((?:wp-|xmlrpc|sites/|filedownload|fetch\\.php|index\\.jsp|default\\.aspx|ProductPdf).*)'],
};
