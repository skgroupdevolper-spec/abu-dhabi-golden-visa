#!/bin/bash
# What could take a website offline: domains, certificates and their renewal, apps after a reboot, logs and disk, databases, 502 protection
echo "== DOMAINS (expiry from the registry)"
for d in brightlink.ae brightlinkconsulting.ae dubaivisaportal.ae visit-saudi.ae goldenvisauae.ai rakgoldenvisa.com goldenvisaabudhabi.com brightlinktyping.com familyvisauae.com dubaigoldenvisa.ai; do
  e=$(curl -s --max-time 15 "https://rdap.org/domain/$d" | python3 -c "import json,sys
try:
  d=json.load(sys.stdin); print(next((x['eventDate'][:10] for x in d.get('events',[]) if x.get('eventAction')=='expiration'),'?'))
except Exception: print('?')")
  [ "$e" = "?" ] && e=$(whois $d 2>/dev/null | grep -iE 'expir|paid-till|renewal' | head -1 | sed 's/^ *//' | cut -c1-60)
  echo "$d  ${e:-unknown}"
done
echo "== CERTIFICATES and automatic renewal"
systemctl list-timers 2>/dev/null | grep -iE 'certbot|acme|lego' | cut -c1-120
ls /etc/letsencrypt/live 2>/dev/null | tr '\n' ' '; echo
for c in /etc/letsencrypt/live/*/cert.pem; do [ -f "$c" ] && echo "$(basename $(dirname $c)) ends $(openssl x509 -enddate -noout -in $c | cut -d= -f2)"; done
crontab -l 2>/dev/null | grep -iE 'certbot|acme' | cut -c1-120
ls /root/.acme.sh 2>/dev/null | head -3
echo "== APPS COME BACK AFTER A REBOOT (pm2 startup per user)"
for u in $(ls /home); do [ -d /home/$u/.pm2 ] || continue; en=$(systemctl is-enabled pm2-$u 2>/dev/null); dump=$([ -s /home/$u/.pm2/dump.pm2 ] && echo saved || echo NOT-SAVED); echo "$u service=${en:-none} list=$dump"; done
echo "== DATABASES / SERVICES enabled"
for s in nginx postgresql mysql mariadb redis-server php8.3-fpm php8.2-fpm php8.1-fpm fail2ban; do st=$(systemctl is-active $s 2>/dev/null); [ "$st" = "inactive" ] && [ "$(systemctl is-enabled $s 2>/dev/null)" = "" ] && continue; echo "$s active=$st enabled=$(systemctl is-enabled $s 2>/dev/null)"; done
echo "== LOGS and DISK"
df -h / | tail -1
du -sh /var/log 2>/dev/null; du -sh /home/*/.pm2/logs 2>/dev/null | sort -h | tail -4
for u in $(ls /home); do [ -d /home/$u/.pm2 ] && sudo -u $u pm2 ls 2>/dev/null | grep -q logrotate && echo "$u has pm2-logrotate"; done
ls /etc/logrotate.d | tr '\n' ' '; echo
echo "== 502 PROTECTION (stale pages while an app restarts)"
grep -rhoE 'proxy_cache_use_stale[^;]*;|proxy_cache_path[^;]*;' /etc/nginx/ 2>/dev/null | sort | uniq -c
grep -rlE 'proxy_cache bl' /etc/nginx/sites-enabled 2>/dev/null | xargs -n1 basename 2>/dev/null | tr '\n' ' '; echo
echo "== MEMORY LIMITS of the apps"
for u in $(ls /home); do [ -d /home/$u/.pm2 ] || continue; sudo -u $u pm2 jlist 2>/dev/null | python3 -c "import json,sys
for p in json.load(sys.stdin): e=p['pm2_env']; print('$u', p['name'], 'limit', (e.get('max_memory_restart') or 0)//1048576, 'MB now', p['monit']['memory']//1048576, 'MB instances', e.get('instances'), e.get('exec_mode'))" ; done
echo "== SWAP"; swapon --show 2>/dev/null; free -m | tail -1
echo RISK-DONE
