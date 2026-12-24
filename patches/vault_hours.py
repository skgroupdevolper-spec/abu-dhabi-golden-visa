# Website side of the console's "admin stays open" time: the one-time link may carry h (hours) signed with the
# site's secret; the browser pass then lasts that long (1–168 hours, 12 when not given). Run in a website folder.
import re, sys, subprocess
v = 'src/lib/vault.ts'
s = open(v, encoding='utf8').read()
if 'hoursFrom' not in s:
    a = "export async function gateCookieValue() {\n  const exp = Math.floor(Date.now() / 1000) + 12 * 3600;"
    assert s.count(a) == 1, 'vault gateCookieValue'
    s = s.replace(a, """/** the hours the console chose for this website (signed with the secret); 12 when missing or not valid */
export async function hoursFrom(q: URLSearchParams) {
  const t = q.get('t'), h = q.get('h'), hs = q.get('hs');
  const n = Math.round(Number(h));
  if (!t || !h || !hs || !Number.isFinite(n) || n < 1 || n > 168) return 12;
  return same(hs, b64u(await sign(`hours.${t}.${n}`))) ? n : 12;
}
export async function gateCookieValue(hours = 12) {
  const exp = Math.floor(Date.now() / 1000) + hours * 3600;""")
    open(v, 'w', encoding='utf8').write(s)
files = subprocess.run(['grep', '-rl', 'await gateCookieValue()', 'src'], capture_output=True, text=True).stdout.split()
for f in files:
    t = open(f, encoding='utf8').read()
    lines = t.split('\n'); out = []
    for ln in lines:
        if 'await gateCookieValue()' in ln and '12 * 3600' in ln:
            ind = re.match(r'\s*', ln).group(0)
            out.append(ind + 'const GH = await hoursFrom(new URL(req.url).searchParams);')
            ln = ln.replace('await gateCookieValue()', 'await gateCookieValue(GH)').replace('maxAge: 12 * 3600', 'maxAge: GH * 3600')
        out.append(ln)
    t2 = '\n'.join(out)
    if t2 != t:
        # import hoursFrom next to gateCookieValue
        t2 = re.sub(r"(import \{[^}]*\bgateCookieValue\b)", r"\1, hoursFrom", t2, count=1)
        open(f, 'w', encoding='utf8').write(t2); print('changed', f)
print('vault ok')
