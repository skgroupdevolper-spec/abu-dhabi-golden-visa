#!/bin/bash
# Puts the old domain back as the site (use the newest backup). DNS of goldenvisaabudhabi.com must go back to xCloud (192.248.161.247).
S=/root/domain-move; B=$(ls -d $S/bak-* 2>/dev/null | tail -1)
A=/var/www/www.abudhabigoldenvisa.com; D=/home/hollow_cavern/adgv-data
rm -f /etc/nginx/sites-enabled/goldenvisaabudhabi.com.conf
if [ -n "$B" ]; then
  cp -p $B/old.conf /etc/nginx/sites-enabled/abudhabigoldenvisa.com.conf
  cp -p $B/env $A/.env; cp -p $B/settings.json $B/posts.json $D/
fi
nginx -t && systemctl reload nginx; echo "ROLLBACK nginx+settings done from ${B:-none}; revert main and run bl-deploy $A"
