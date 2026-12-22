#!/bin/bash
# Step 1 (after DNS of the new domain points to this server): certificate + new domain serves the site.
set -e
S=/root/domain-move; N=/etc/nginx/sites-enabled/goldenvisaabudhabi.com.conf
for h in goldenvisaabudhabi.com www.goldenvisaabudhabi.com app.goldenvisaabudhabi.com; do
  dig +short @1.1.1.1 $h A | grep -q '^72\.60\.235\.161$' || { echo "STOP: DNS of $h does not point to this server yet"; exit 1; }
done
cp $S/new-http.conf $N && nginx -t && systemctl reload nginx
certbot certonly --webroot -w /var/www/_acme --cert-name goldenvisaabudhabi.com -d goldenvisaabudhabi.com -d www.goldenvisaabudhabi.com -d app.goldenvisaabudhabi.com --non-interactive --agree-tos --register-unsafely-without-email --keep-until-expiring
cp $S/new.conf $N && nginx -t && systemctl reload nginx
echo GOLIVE1-DONE
