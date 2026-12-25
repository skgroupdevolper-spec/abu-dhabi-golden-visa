#!/usr/bin/env python3
"""Friendly "one moment, the page is updating" screen for the app.* sites (dashboards, FV admin), like the main sites.
Only nginx's own 502/503/504 (app restarting) show it; the apps' own answers are not changed.
Backs up each file first; checks nginx; if the check fails every file is put back. Nothing is reloaded here.
Usage: bl_down_apps.py [--apply]"""
import re, shutil, subprocess, sys, time, os

FILES = ['app.brightlink.ae.conf', 'app.dubaivisaportal.ae.conf', 'app.familyvisauae.com.conf', 'app.goldenvisauae.ai.conf', 'app.rakgoldenvisa.com.conf']
D = '/etc/nginx/sites-enabled/'
ADD = (' error_page 502 503 504 =503 /__bl-down.html;'
       ' location = /__bl-down.html { root /var/www/_bl; internal; add_header Retry-After 10 always; add_header Cache-Control "no-store" always; }')
apply = '--apply' in sys.argv
assert os.path.isfile('/var/www/_bl/__bl-down.html'), 'the update page is missing'
ts = time.strftime('%Y%m%d-%H%M%S')
os.makedirs('/root/nginx-bak', exist_ok=True)
done = []
for n in FILES:
    p = os.path.realpath(D + n)
    s = open(p).read()
    if '__bl-down' in s:
        print('already has it:', n); continue
    # the HTTPS server block: its server_name line gets the two directives after it
    m = re.search(r'listen 443[^;]*;[^{}]*?server_name [^;]+;', s)
    if not m:
        print('SKIP (no https block found):', n); continue
    new = s[:m.end()] + ADD + s[m.end():]
    print(('change: ' if apply else 'would change: ') + n)
    if apply:
        b = '/root/nginx-bak/%s.%s' % (n, ts)
        shutil.copy2(p, b)
        open(p, 'w').write(new)
        done.append((p, b))
if apply and done:
    t = subprocess.run(['nginx', '-t'], capture_output=True, text=True)
    if t.returncode != 0:
        for p, b in done:
            shutil.copy2(b, p)
        print('NGINX CHECK FAILED - every file put back as it was\n' + t.stderr)
        sys.exit(1)
    print('nginx check ok; backups in /root/nginx-bak (*.%s)' % ts)
