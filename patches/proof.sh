#!/bin/bash
# Proof check: scanner gone, databases healthy, speed (phone), and then the full final check
echo "== SCANNER"
for p in /opt/blscan /root/.cache/ms-playwright; do [ -e $p ] && echo "  STILL THERE: $p" || echo "  gone: $p"; done
n=$(pgrep -fc 'blscan|ms-playwright|chrome-headless|headless_shell'); echo "  scanner programs running: $n"
echo "== DATABASES (read-only health check)"
for f in $(ls /var/www/*/prisma/*.db /var/www/*/*.db /var/www/*/data/*.db 2>/dev/null | grep -v '\.bak'); do
  r=$(python3 -c "import sqlite3,sys;c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);print(c.execute('pragma quick_check').fetchone()[0])" "$f" 2>&1 | tail -1)
  echo "  $r  $f ($(du -h "$f" | cut -f1))"
done
for s in postgresql mysql mariadb; do a=$(systemctl is-active $s 2>/dev/null); [ "$a" = active ] && echo "  $s: active"; done
echo "== SPEED on a phone (first byte / full page, size sent)"
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
for u in https://brightlink.ae/en https://brightlink.ae/ar https://brightlinkconsulting.ae/ https://brightlinkconsulting.ae/ar/ https://dubaivisaportal.ae/ https://dubaivisaportal.ae/ar/ https://visit-saudi.ae/ https://visit-saudi.ae/ar/ https://goldenvisauae.ai/ https://goldenvisauae.ai/ar https://rakgoldenvisa.com/ https://rakgoldenvisa.com/ar https://www.goldenvisaabudhabi.com/ https://www.goldenvisaabudhabi.com/ar/ https://brightlinktyping.com/ https://brightlinktyping.com/ar https://familyvisauae.com/ https://familyvisauae.com/ar/ https://dubaigoldenvisa.ai/ https://dubaigoldenvisa.ai/ar/; do
  curl -s -o /dev/null -A "$UA" -H 'Accept-Encoding: br, gzip' -w "  %{http_code}  first byte %{time_starttransfer}s  full %{time_total}s  %{size_download} bytes  $u\n" "$u"
done
echo PROOF-DONE
