#!/bin/bash
# bl-warm <site dir>: after a deploy, opens every page in the site's sitemap once, 3 at a time and at low priority,
# so the first real visitor of each page gets a ready page instead of waiting for it to be made.
# Installed as /usr/local/sbin/bl-warm; /usr/local/bin/bl-deploy runs it 90 s after each deploy.
D=$(basename "$1"); [ -n "$D" ] || exit 0
exec 9>/run/bl-warm.lock; flock -w 3600 9 || exit 0
SM=$(curl -skL -m 30 "https://$D/sitemap.xml")
LOCS=$(echo "$SM" | grep -oE '<loc>[^<]+</loc>' | sed -E 's#</?loc>##g; s#&amp;#\&#g')
if echo "$SM" | grep -q '<sitemapindex'; then LOCS=$(for m in $LOCS; do curl -skL -m 30 "$m" | grep -oE '<loc>[^<]+</loc>' | sed -E 's#</?loc>##g; s#&amp;#\&#g'; done); fi
echo "$LOCS" | grep -E '^https://' | nice -n 15 xargs -P 3 -I{} curl -sk -o /dev/null -m 60 "{}"
echo "$(date -u +%FT%TZ) warmed $D $(echo "$LOCS" | grep -c '^https://') pages" >> /root/bl-warm.log
