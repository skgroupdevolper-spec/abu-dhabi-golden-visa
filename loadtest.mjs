// node loadtest.mjs <host> <concurrency> <total> [path...]  -> many visitors at once on this server (127.0.0.1)
import https from 'node:https';
const [host, conc = '50', total = '500', ...paths] = process.argv.slice(2);
const P = paths.length ? paths : ['/'];
const agent = new https.Agent({ keepAlive: true, maxSockets: Number(conc) });
const times = [], codes = {}; let i = 0, errs = 0;
const one = (path) => new Promise((res) => {
  const t = performance.now();
  const r = https.get({ host: '127.0.0.1', servername: host, path, headers: { host, 'accept-encoding': 'gzip', 'user-agent': 'bl-loadtest' }, agent, rejectUnauthorized: false, timeout: 30000 }, (s) => {
    s.resume(); s.on('end', () => { times.push(performance.now() - t); codes[s.statusCode] = (codes[s.statusCode] || 0) + 1; res(); });
  });
  r.on('error', () => { errs++; res(); }); r.on('timeout', () => { r.destroy(); });
});
const t0 = performance.now();
await Promise.all(Array.from({ length: Number(conc) }, async () => { while (i < Number(total)) { const k = i++; await one(P[k % P.length]); } }));
const sec = (performance.now() - t0) / 1000; times.sort((a, b) => a - b);
const q = (p) => Math.round(times[Math.min(times.length - 1, Math.floor(times.length * p))] || 0);
console.log(`${host.padEnd(28)} ${conc} at once, ${total} req: ${Math.round(Number(total) / sec)} req/s  p50 ${q(.5)}ms  p95 ${q(.95)}ms  max ${q(1)}ms  codes ${JSON.stringify(codes)} errors ${errs}`);
