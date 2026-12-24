#!/bin/bash
# 1) gentler cache warming after a deploy: one page at a time with a short pause (3 at a time slowed the sites for visitors)
# 2) brightlink.ae and brightlinkconsulting.ae started again from their process file, so the new memory room (3.5 GB) applies
set -e
W=/usr/local/sbin/bl-warm
cp $W /root/bl-warm.bak-$(date +%s)
sed -i 's#nice -n 15 xargs -P 3 -I{} curl -sk -o /dev/null -m 60 "{}"#nice -n 15 xargs -P 1 -I{} sh -c '"'"'curl -sk -o /dev/null -m 60 "$1"; sleep 0.3'"'"' _ "{}"#' $W
sed -i 's#once, 3 at a time and at low priority#once, one at a time with a short pause and at low priority#' $W
grep -n 'xargs' $W
for d in /var/www/brightlink.ae /var/www/brightlinkconsulting.ae; do
  bl-deploy $d > /root/dep-mem-$(basename $d).log 2>&1 || { echo "deploy failed $d"; tail -3 /root/dep-mem-$(basename $d).log; continue; }
  u=$(stat -c %U $d)
  sudo -H -u $u bash -c "cd $d && pm2 delete brightlink-next >/dev/null 2>&1; pm2 start ecosystem.config.js >/dev/null && pm2 save >/dev/null"
  sleep 20
  sudo -u $u pm2 jlist | python3 -c "import json,sys
for p in json.load(sys.stdin): e=p['pm2_env']; print('$d', p['name'], e['status'], 'limit', (e.get('max_memory_restart') or 0)//1048576, 'MB', e.get('node_args'))"
  echo "$d home: $(curl -s -o /dev/null -w '%{http_code}' https://$(basename $d)/)"
done
find /var/cache/nginx/bl -type f -delete
echo MEM-APPLY-DONE
