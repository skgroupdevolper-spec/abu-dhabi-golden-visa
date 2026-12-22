import path from 'path';
import os from 'os';
import fs from 'fs';
import { fileURLToPath } from 'node:url';

// Link to the private security console: .vault-gate.json in the website user's home folder (never in git, kept across deploys).
function vaultGate() {
  for (const f of ['.vault-gate.json', path.join(os.homedir(), '.vault-gate.json')]) {
    try {
      const v = JSON.parse(fs.readFileSync(f, 'utf8'));
      if (v.site && v.secret && v.url) return { VAULT_SITE_ID: String(v.site), VAULT_SECRET: String(v.secret), VAULT_URL: String(v.url) };
    } catch {
      /* not linked */
    }
  }
  return {};
}
const VAULT = vaultGate();

/** @type {import('next').NextConfig} */
const nextConfig = {
  env: { ...VAULT },
  trailingSlash: true,
  poweredByHeader: false,
  // Pages are rebuilt in the background; never let a cache keep an old copy for long.
  expireTime: 600,
  // Page cache in memory (see cache-handler.cjs): saves in the admin never depend on writing cache files.
  cacheHandler: fileURLToPath(new URL('./cache-handler.cjs', import.meta.url)),
  cacheMaxMemorySize: 0,
  images: { formats: ['image/avif', 'image/webp'] },
  // Client and team document uploads go through server actions.
  experimental: {
    // On the shared hosting server use one build worker, so the other sites stay fast while it builds.
    ...(process.env.CI ? {} : { cpus: 1 }),
    serverActions: {
      bodySizeLimit: '16mb',
      // Forms post through proxies (Codespaces preview, xCloud, the app. subdomain): allow these origins.
      allowedOrigins: ['localhost:3000', '*.app.github.dev', '*.github.dev', 'goldenvisaabudhabi.com', '*.goldenvisaabudhabi.com', 'abudhabigoldenvisa.com', '*.abudhabigoldenvisa.com', '*.1wp.site'],
    },
  },
  // Familiar client addresses (as in Odoo-style portals): /web/login and /my open the customer dashboard.
  async redirects() {
    const ph = process.env.PORTAL_HOST;
    const main = ph ? { missing: [{ type: 'host', value: ph }] } : {};
    const app = ph ? [
      { source: '/web/login', destination: '/login/', permanent: false, has: [{ type: 'host', value: ph }] },
      { source: '/web', destination: '/login/', permanent: false, has: [{ type: 'host', value: ph }] },
      { source: '/my', destination: '/', permanent: false, has: [{ type: 'host', value: ph }] },
      { source: '/my/:path*', destination: '/', permanent: false, has: [{ type: 'host', value: ph }] },
    ] : [];
    return [
      ...app,
      { source: '/web/login', destination: '/portal/login/', permanent: false, ...main },
      { source: '/web', destination: '/portal/login/', permanent: false, ...main },
      { source: '/my', destination: '/portal/', permanent: false, ...main },
      { source: '/my/:path*', destination: '/portal/', permanent: false, ...main },
      { source: '/login', destination: '/portal/login/', permanent: false, ...main },
      // Common guessed addresses that would otherwise 404.
      { source: '/favicon.ico', destination: '/icon.png', permanent: true },
      { source: '/privacy-policy', destination: '/privacy/', permanent: true },
      { source: '/privacy-policy/', destination: '/privacy/', permanent: true },
      { source: '/cost-calculator', destination: '/golden-visa-cost/', permanent: true },
      { source: '/cost-calculator/', destination: '/golden-visa-cost/', permanent: true },
      // Pages of the old website that Google still has: sent (301) to the matching new pages, so they are not lost.
      ...[
        ['/abu-dhabi-retirement-visa', '/retirement-visa/'],
        ['/about-us', '/about/'],
        ['/contact-us', '/contact/'],
        ['/uae-virtual-work-residency-visa-icp', '/remote-work-visa/'],
        ['/abu-dhabi-golden-visa-for-real-estate-investors', '/golden-visa/property-investment/'],
        ['/golden-visa-in-abu-dhabi-via-property-investment', '/golden-visa/property-investment/'],
        ['/feed', '/feed.xml'],
        ['/latest-news-blogs', '/blog/'],
        ['/abu-dhabi-golden-visa-guide-2026', '/blog/abu-dhabi-golden-visa-complete-guide/'],
        ['/uae-virtual-work-residency-visa-through-icp', '/remote-work-visa/'],
        ['/category/abu-dhabi-golden-visa', '/golden-visa/'],
        ['/category/virtual-work-residency', '/remote-work-visa/'],
      ].flatMap(([from, to]) => [{ source: from, destination: to, permanent: true }, { source: `${from}/`, destination: to, permanent: true }]),
      { source: '/category/:slug*', destination: '/blog/', permanent: true },
    ];
  },
  async headers() {
    return [
      { source: '/images/:path*', headers: [{ key: 'Cache-Control', value: 'public, max-age=2592000, stale-while-revalidate=86400' }] },
      { source: '/brand/:path*', headers: [{ key: 'Cache-Control', value: 'public, max-age=2592000, stale-while-revalidate=86400' }] },
      {
        source: '/:path*',
        headers: [
          { key: 'X-Content-Type-Options', value: 'nosniff' },
          { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
          { key: 'X-Frame-Options', value: 'SAMEORIGIN' },
          { key: 'Strict-Transport-Security', value: 'max-age=31536000; includeSubDomains' },
          { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=(), payment=(self)' },
          { key: 'X-DNS-Prefetch-Control', value: 'on' },
        ],
      },
    ];
  },
};

export default nextConfig;
