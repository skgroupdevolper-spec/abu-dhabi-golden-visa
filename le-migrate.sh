#!/bin/bash
# Moves every nginx site that still uses a certificate copied from xCloud (/root/xcloud-le, never renewed)
# to its own Let's Encrypt certificate (renewed by the certbot timer). A site is changed only after its new
# certificate was issued; nginx is tested before each reload and the old config is restored if the test fails.
B=/root/le-migrate-bak-$(date +%F-%H%M); mkdir -p $B
for f in $(grep -l "xcloud-le/live" /etc/nginx/sites-enabled/*); do
  old=$(grep -o "xcloud-le/live/[^/]*" $f | head -1 | cut -d/ -f3)
  root=$(grep -o "acme-challenge/ *{ *root [^;]*" $f | head -1 | awk '{print $NF}'); root=${root:-/var/www/_acme}
  names=""; for n in $(grep -o "server_name [^;]*" $f | head -1 | cut -d' ' -f2-); do
    [ -n "$(dig +short @1.1.1.1 $n A | tail -1)" ] && names="$names -d $n"; done
  [ -z "$names" ] && { echo "SKIP $f (no name resolves)"; continue; }
  if certbot certonly --webroot -w $root --cert-name $old $names --non-interactive --agree-tos --register-unsafely-without-email --keep-until-expiring >/tmp/le-$old.log 2>&1; then
    cp -p $f $B/
    sed -i "s#/root/xcloud-le/live/$old/#/etc/letsencrypt/live/$old/#g" $f
    if nginx -t >/dev/null 2>&1; then systemctl reload nginx; echo "OK   $old ($names)"; else cp -p $B/$(basename $f) $f; echo "BACK $old (nginx test failed, old config kept)"; fi
  else echo "FAIL $old: $(grep -m1 -i 'detail\|error' /tmp/le-$old.log | cut -c1-150)"; fi
done
echo "backup: $B"; echo LE-DONE
