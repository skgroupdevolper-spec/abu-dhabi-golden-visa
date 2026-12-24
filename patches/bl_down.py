# A friendly page instead of nginx's "502 Bad Gateway" while a website's app restarts (a few seconds after a deploy):
# 503 + Retry-After (search engines come back later, no ranking harm), the page reloads itself every 3 seconds.
import os, re, shutil, subprocess, sys, time
HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>One moment…</title><meta http-equiv="refresh" content="3">
<style>html,body{height:100%;margin:0}body{display:grid;place-items:center;font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#faf8f5;color:#1c1917;text-align:center}
.b{padding:28px}.s{width:42px;height:42px;margin:0 auto 18px;border:4px solid #e7e0d6;border-top-color:#b8864b;border-radius:50%;animation:r 1s linear infinite}
@keyframes r{to{transform:rotate(360deg)}}h1{font-size:20px;margin:0 0 6px}p{margin:2px 0;color:#57534e}</style></head>
<body><div class="b"><div class="s"></div><h1>One moment, the page is updating…</h1><p dir="rtl">لحظة واحدة، يتم تحديث الصفحة…</p><p dir="rtl">ایک لمحہ، صفحہ اپ ڈیٹ ہو رہا ہے…</p>
<p>It opens again by itself in a few seconds.</p></div><script>setTimeout(function(){location.reload()},3000)</script></body></html>"""
os.makedirs('/var/www/_bl', exist_ok=True)
open('/var/www/_bl/__bl-down.html', 'w').write(HTML)
os.chmod('/var/www/_bl', 0o755); os.chmod('/var/www/_bl/__bl-down.html', 0o644)
snip = '/etc/nginx/snippets/bl-microcache.conf'
LOC = '  location = /__bl-down.html { root /var/www/_bl; internal; add_header Retry-After 10 always; add_header Cache-Control "no-store" always; }\n'
backup = {}
s = open(snip).read(); backup[snip] = s
if '__bl-down' not in s:
    open(snip, 'w').write(s.rstrip('\n') + '\n# while the app restarts: a friendly page (503 + Retry-After) instead of "502 Bad Gateway"\nerror_page 502 503 504 =503 /__bl-down.html;\n')
changed = []
for f in sorted(os.listdir('/etc/nginx/sites-enabled')):
    p = os.path.join('/etc/nginx/sites-enabled', f)
    t = open(p).read()
    if 'bl-microcache.conf' not in t or '__bl-down' in t: continue
    backup[p] = t
    out, pos = [], 0
    for m in re.finditer(r'include\s+snippets/bl-microcache\.conf', t):
        ls = t.rfind('location', pos, m.start())
        ls = t.rfind('\n', 0, ls) + 1
        out.append(t[pos:ls]); out.append(LOC); pos = ls
    out.append(t[pos:])
    open(p, 'w').write(''.join(out)); changed.append(f)
r = subprocess.run(['nginx', '-t'], capture_output=True, text=True)
if r.returncode != 0:
    for p, t in backup.items(): open(p, 'w').write(t)
    print('NGINX TEST FAILED, everything put back:\n' + r.stderr[-600:]); sys.exit(1)
subprocess.run(['systemctl', 'reload', 'nginx'])
os.makedirs('/root/nginx-bak', exist_ok=True)
stamp = time.strftime('%Y%m%d%H%M%S')
for p, t in backup.items(): open(f'/root/nginx-bak/{os.path.basename(p)}.{stamp}', 'w').write(t)
print('OK, friendly page on:', ' '.join(changed))
