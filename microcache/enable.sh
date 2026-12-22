#!/bin/bash
# enable.sh <site-conf-name>...  adds the micro-cache to the public "location / {" of each nginx site (443 blocks),
# tests nginx and reloads; restores the backup if the test fails. Idempotent.
set -u
S=/root/microcache; B=/root/microcache-bak-$(date +%F-%H%M); mkdir -p $B /var/cache/nginx/bl
chown www-data:www-data /var/cache/nginx/bl 2>/dev/null
cp $S/bl-microcache-http.conf /etc/nginx/conf.d/bl-microcache-http.conf
cp $S/bl-microcache.conf /etc/nginx/snippets/bl-microcache.conf
for n in "$@"; do
  f=/etc/nginx/sites-enabled/$n.conf; [ -f $f ] || { echo "no $f"; continue; }
  grep -q "snippets/bl-microcache.conf" $f && { echo "already $n"; continue; }
  cp -p $f $B/
  # first "location / {" of every server block that listens on 443 and proxies to the app
  python3 - "$f" <<'PY'
import re,sys
p=sys.argv[1]; s=open(p).read()
out=[]; i=0
for blk in re.split(r'(?=^server\s*\{)', s, flags=re.M):
    if 'listen 443' in blk and 'proxy_pass' in blk and 'return 301 https://www.goldenvisaabudhabi.com' not in blk and 'return 301 https://app.goldenvisaabudhabi.com' not in blk:
        blk=re.sub(r'(location\s+/\s*\{)', r'\1 include snippets/bl-microcache.conf;', blk, count=1)
    out.append(blk)
open(p,'w').write(''.join(out))
PY
  echo "patched $n"
done
if nginx -t >/dev/null 2>&1; then systemctl reload nginx; echo RELOADED; else echo "NGINX TEST FAILED - restoring"; nginx -t 2>&1 | tail -3; for f in $B/*.conf; do cp -p $f /etc/nginx/sites-enabled/; done; nginx -t >/dev/null 2>&1 && systemctl reload nginx; fi
echo "backup: $B"
