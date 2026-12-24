#!/bin/bash
# Every website: its API addresses answer (no 5xx), databases up, and what failed in the app logs in the last 24 hours
echo "== SERVICES"
for s in nginx postgresql mysql mariadb redis-server php8.3-fpm cron; do a=$(systemctl is-active $s 2>/dev/null); [ "$a" = "inactive" ] || [ -z "$a" ] && [ "$(systemctl is-enabled $s 2>/dev/null)" = "" ] && continue; echo "$s: $a / $(systemctl is-enabled $s 2>/dev/null)"; done
echo "== API ADDRESSES (GET only; 2xx/3xx/4xx = answering, 5xx/000 = problem)"
chk(){ c=$(curl -s -o /dev/null -m 20 -w '%{http_code}' "$1"); case $c in 5*|000) echo "  !! $c $1";; *) echo "  ok $c $1";; esac; }
for d in brightlink.ae brightlinkconsulting.ae dubaivisaportal.ae visit-saudi.ae; do echo "$d"; for p in / /sitemap.xml /robots.txt /api/chat "/api/chat?sessionId=x&visitorId=y" /api/config /api/fx /api/status /api/posts /api/reviews /api/site-i18n /api/ui-text; do chk "https://$d$p"; done; done
for d in goldenvisauae.ai rakgoldenvisa.com; do echo "$d"; for p in / /sitemap.xml /robots.txt /api/chat /api/fx /api/status /ar; do chk "https://$d$p"; done; done
for d in app.goldenvisauae.ai app.rakgoldenvisa.com app.brightlink.ae app.dubaivisaportal.ae app.familyvisauae.com; do echo "$d"; for p in / /api/chat/ /portal/ /apply/; do chk "https://$d$p"; done; done
for d in www.goldenvisaabudhabi.com brightlinktyping.com; do echo "$d"; for p in / /sitemap.xml /api/chat/ /blog/ /ar/ /contact/ /indexnow-key.txt; do chk "https://$d$p"; done; done
echo "familyvisauae.com"; for p in / /ar/ /insights /contact /sitemap.xml; do chk "https://familyvisauae.com$p"; done
echo "dubaigoldenvisa.ai"; for p in / /ar/ /blog/ /dgv-app/api/chat/ /dgv-app/bridge.js /sitemap.xml; do chk "https://dubaigoldenvisa.ai$p"; done
echo "== DATABASE + OUTSIDE SERVICES FAILING in app logs (last ~24h, counts)"
for u in $(ls /home); do [ -d /home/$u/.pm2/logs ] || continue
  for f in /home/$u/.pm2/logs/*error*.log; do [ -s "$f" ] || continue
    out=$(tail -c 3000000 "$f" | grep -aoiE "P1001|P1017|P2024|ECONNREFUSED|ETIMEDOUT|EAI_AGAIN|ENOTFOUND|socket timeout|connection (closed|terminated)|too many connections|SMTP|nodemailer|Invalid login|EAUTH|whatsapp[^ ]* (error|failed)|Gemini HTTP [0-9]+|OpenAI|ziina[^ ]* (error|failed)|cloudflare[^ ]* (error|failed)|401 Unauthorized|403 Forbidden|out of memory|heap out of memory|ENOSPC|EACCES|Unhandled|uncaught" | tr 'A-Z' 'a-z' | sort | uniq -c | sort -rn | head -8 | tr '\n' ';')
    [ -n "$out" ] && echo "$u $(basename $f): $out"
  done
done
echo "== NGINX errors last 24h (top)"
grep -ahE "^$(date -u +%Y/%m/%d)|^$(date -u -d yesterday +%Y/%m/%d)" /var/log/nginx/error.log | grep -oE "(connect\(\) failed[^,]*|upstream timed out|no live upstreams|upstream prematurely closed)[^,]*, client[^,]*, server: [^,]*" | sed -E 's/, client: [^,]*//' | sort | uniq -c | sort -rn | head -12 | cut -c1-170
echo APICHECK-DONE
