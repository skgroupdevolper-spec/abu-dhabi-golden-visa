#!/bin/bash
# bl-deepcheck: deep health check of every website on this server. Read-only: it changes nothing.
# Output: /root/deepcheck/report.txt (+ details per site). Run: /root/deepcheck.sh
OUT=/root/deepcheck; mkdir -p $OUT; R=$OUT/report.txt; : > $R
SITES="www.goldenvisaabudhabi.com rakgoldenvisa.com brightlinkconsulting.ae www.brightlink.ae brightlinktyping.com dubaigoldenvisa.ai dubaivisaportal.ae familyvisauae.com goldenvisauae.ai visit-saudi.ae"
PORTALS="app.goldenvisaabudhabi.com app.rakgoldenvisa.com app.brightlink.ae app.dubaivisaportal.ae app.familyvisauae.com app.goldenvisauae.ai"
say(){ echo "$*" | tee -a $R; }
code(){ curl -sk -o /dev/null -w '%{http_code}' --max-time 20 --resolve "$1:443:127.0.0.1" "https://$1$2"; }
say "=== DEEP CHECK $(date -u +%F' '%H:%M) UTC ==="
say "--- server"; say "$(uptime | sed 's/^ *//')"; say "$(free -h | awk 'NR==2{print "RAM used "$3" of "$2", available "$7}')"; say "$(df -h / | awk 'NR==2{print "Disk used "$3" of "$2" ("$5")"}')"
say "swap: $(free -h | awk '/Swap/{print $3" of "$2}')  nginx: $(systemctl is-active nginx)  cron: $(systemctl is-active cron)"
say "--- apps (pm2)"
for u in $(ps -eo user:20,cmd | grep "PM2 v" | grep -v grep | awk '{print $1}' | sort -u); do
  sudo -u $u pm2 jlist 2>/dev/null | python3 -c "
import sys,json,time
for p in json.load(sys.stdin):
  e=p['pm2_env']; up=int((time.time()*1000-e.get('pm_uptime',0))/60000)
  flag='' if e['status']=='online' else '  <-- PROBLEM'
  print(f\"{p['name'][:30]:31} {e['status']:8} up {up}min restarts {e['restart_time']} mem {p['monit']['memory']//1048576}MB cpu {p['monit']['cpu']}%{flag}\")" | tee -a $R
done
say "--- SSL (days left) + renewal test"
for h in $SITES $PORTALS www.abudhabigoldenvisa.com; do
  e=$(echo | timeout 6 openssl s_client -connect 127.0.0.1:443 -servername $h 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)
  d=$(( ($(date -d "$e" +%s 2>/dev/null || echo 0) - $(date +%s)) / 86400 )); f=''; [ $d -lt 20 ] && f='  <-- RENEW SOON'
  say "$h ${d}d$f"
done
say "certbot renew dry-run: $(certbot renew --dry-run 2>&1 | grep -iE 'all simulated renewals succeeded|failed|error' | head -3 | tr '\n' ' ')"
say "--- DNS (public) -> should be 72.60.235.161 or Cloudflare"
for h in $SITES $PORTALS; do say "$h $(dig +short @1.1.1.1 $h A | tail -1)"; done
say "--- each site: home, robots, sitemap, every asset and every internal link on 6 pages"
for h in $SITES; do
  D=$OUT/$h; mkdir -p $D; : > $D/bad.txt
  hc=$(code $h /); rc=$(code $h /robots.txt); sc=$(code $h /sitemap.xml)
  curl -sk --max-time 30 --resolve "$h:443:127.0.0.1" "https://$h/sitemap.xml" -o $D/sitemap.xml
  # pages: home + 5 from the sitemap (follows a sitemap index one level)
  locs=$(grep -o '<loc>[^<]*' $D/sitemap.xml | sed 's/<loc>//')
  if echo "$locs" | head -1 | grep -q '\.xml'; then sub=$(echo "$locs" | head -1); locs=$(curl -sk --max-time 30 --resolve "$h:443:127.0.0.1" "$sub" | grep -o '<loc>[^<]*' | sed 's/<loc>//'); fi
  pages="/ $(echo "$locs" | sed "s#https\?://[^/]*##" | shuf -n 5 --random-source=<(yes) | tr '\n' ' ')"
  : > $D/urls.txt
  for p in $pages; do
    curl -sk --max-time 30 --resolve "$h:443:127.0.0.1" "https://$h$p" -o $D/page.html
    # src/href on the same host (relative or absolute), no mailto/tel/#/javascript
    grep -oE '(src|href)="[^"]+"' $D/page.html | sed -E 's/^(src|href)="//; s/"$//; s/&amp;/\&/g' \
      | grep -vE '^(mailto:|tel:|#|javascript:|data:|whatsapp:|sms:)' \
      | sed -E "s#^https?://($h|${h#www.})##" | grep -E '^/' | grep -v '^//' >> $D/urls.txt
  done
  sort -u $D/urls.txt -o $D/urls.txt; n=$(wc -l < $D/urls.txt)
  cat $D/urls.txt | xargs -P 8 -I{} sh -c "c=\$(curl -sk -o /dev/null -w '%{http_code}' --max-time 20 --resolve '$h:443:127.0.0.1' 'https://$h{}'); case \$c in 2*|3*) ;; *) echo \"\$c {}\";; esac" >> $D/bad.txt
  b=$(wc -l < $D/bad.txt); f=''; [ "$hc" != 200 ] && f='  <-- HOME NOT 200'; [ $b -gt 0 ] && f="$f  <-- $b broken"
  say "$h home=$hc robots=$rc sitemap=$sc sitemap-urls=$(echo "$locs" | grep -c .) checked-links/files=$n broken=$b$f"
  [ $b -gt 0 ] && head -8 $D/bad.txt | sed 's/^/     /' | tee -a $R
done
say "--- portals (login pages)"
for h in $PORTALS; do say "$h /=$(code $h /) /login/=$(code $h /login/)"; done
say "--- forms: empty enquiry must be refused, page must answer (no lead is saved)"
for h in $SITES; do
  for ep in /api/lead /api/leads /api/enquiry /api/contact; do
    c=$(curl -sk -o /dev/null -w '%{http_code}' --max-time 15 --resolve "$h:443:127.0.0.1" -X POST -H 'content-type: application/json' -d '{}' "https://$h$ep")
    case $c in 404|405|000) ;; *) say "$h POST $ep (empty) -> $c"; break;; esac
  done
done
say "--- outside services reachable from the server"
for t in "smtp.gmail.com 587" "graph.facebook.com 443" "generativelanguage.googleapis.com 443" "api.openai.com 443" "openrouter.ai 443" "api.anthropic.com 443" "github.com 443" "acme-v02.api.letsencrypt.org 443"; do
  set -- $t; timeout 6 bash -c "</dev/tcp/$1/$2" 2>/dev/null && s=ok || s='FAIL  <-- cannot connect'; say "$1:$2 $s"
done
say "--- background jobs"
for c in /etc/cron.d/bl-alive /etc/cron.d/bl-crawl; do say "$c $( [ -f $c ] && echo present || echo MISSING)"; done
say "certbot timer: $(systemctl is-active certbot.timer)"
say "watchdog log (last): $(tail -1 /root/bl-alive.log 2>/dev/null || echo 'no restarts needed')"
say "family visa translator: $(tail -1 /home/familyvisauae/lang-worker.log 2>/dev/null | cut -c1-90)"
say "--- errors in app logs (last 2 hours)"
for f in /home/*/.pm2/logs/*-error*.log; do
  [ -n "$(find $f -mmin -120 2>/dev/null)" ] || continue
  m=$(tail -200 $f | grep -iE 'error|fatal|ECONN|out of memory|unhandled' | grep -viE 'gemini|prepayment|api key|translate|translator|metadataBase|server action|Fontconfig' | tail -2 | cut -c1-150)
  [ -n "$m" ] && say "$(echo $f | cut -d/ -f3): $m"
done
say "=== DONE $(date -u +%H:%M) UTC ==="
