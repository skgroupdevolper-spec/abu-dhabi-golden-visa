#!/bin/bash
# Step 2 (after the domain branch is merged into main): settings, deploy, old domain redirects.
set -e
S=/root/domain-move; O=/etc/nginx/sites-enabled/abudhabigoldenvisa.com.conf
A=/var/www/www.abudhabigoldenvisa.com; D=/home/hollow_cavern/adgv-data; U=hollow_cavern
B=$S/bak-$(date +%F-%H%M); mkdir -p $B
cp -p $O $B/old.conf; cp -p $A/.env $B/env; cp -p $D/settings.json $D/posts.json $B/
sudo -u $U sed -i -e 's#^NEXT_PUBLIC_SITE_URL=.*#NEXT_PUBLIC_SITE_URL=https://www.goldenvisaabudhabi.com#' -e 's#^NEXT_PUBLIC_PORTAL_URL=.*#NEXT_PUBLIC_PORTAL_URL=https://app.goldenvisaabudhabi.com/login/#' -e 's#^PORTAL_HOST=.*#PORTAL_HOST=app.goldenvisaabudhabi.com#' $A/.env
sudo -u $U sed -i 's#"url": "https://www.abudhabigoldenvisa.com"#"url": "https://www.goldenvisaabudhabi.com"#' $D/settings.json
sudo -u $U sed -i 's#https\?://www\.abudhabigoldenvisa\.com#https://www.goldenvisaabudhabi.com#g' $D/posts.json
bl-deploy $A
certbot certonly --webroot -w /var/www/_acme --cert-name abudhabigoldenvisa.com -d abudhabigoldenvisa.com -d www.abudhabigoldenvisa.com -d app.abudhabigoldenvisa.com --non-interactive --agree-tos --register-unsafely-without-email --keep-until-expiring
cp $S/old-redirect.conf $O && nginx -t && systemctl reload nginx
for u in https://www.goldenvisaabudhabi.com/ https://goldenvisaabudhabi.com/ https://app.goldenvisaabudhabi.com/ https://www.abudhabigoldenvisa.com/blog/ https://abudhabigoldenvisa.com/about/ https://app.abudhabigoldenvisa.com/login/; do
  echo "$u -> $(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' $u)"; done
echo "backup: $B"; echo GOLIVE2-DONE
