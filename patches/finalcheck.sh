#!/bin/bash
# Final check: apps online, Security Console link per site, broken links on each home page (en + ar), slow pages
echo "== APPS (pm2, every user)"
for u in $(ls /home) root; do h=$( [ $u = root ] && echo /root || echo /home/$u ); [ -d $h/.pm2 ] || continue
  sudo -u $u pm2 jlist 2>/dev/null | python3 -c "
import json,sys
for p in json.load(sys.stdin):
  e=p['pm2_env']; print('  %-16s %-22s %-8s restarts=%s mem=%dMB'%('$u',p['name'],e['status'],e.get('restart_time'),(p.get('monit') or {}).get('memory',0)//1048576))" 2>/dev/null
done
echo "== SECURITY CONSOLE link (vault-alive) per site"
for d in brightlink.ae brightlinkconsulting.ae dubaivisaportal.ae visit-saudi.ae goldenvisauae.ai rakgoldenvisa.com www.goldenvisaabudhabi.com brightlinktyping.com familyvisauae.com app.familyvisauae.com dubaigoldenvisa.ai; do
  c=$(curl -s -o /dev/null -m 15 -w '%{http_code}' "https://$d/api/vault-alive"); [ "$c" = "404" ] && c="$c $(curl -s -o /dev/null -m 15 -w '%{http_code}' "https://$d/vault-alive")"; echo "  $d $c"; done
echo "== BROKEN LINKS on home pages (internal links, en + ar)"
python3 - <<'EOF'
import re, urllib.request, urllib.parse, concurrent.futures as cf, time
sites=['https://brightlink.ae/en','https://brightlink.ae/ar','https://brightlinkconsulting.ae/','https://brightlinkconsulting.ae/ar/','https://dubaivisaportal.ae/','https://dubaivisaportal.ae/ar/','https://visit-saudi.ae/','https://visit-saudi.ae/ar/','https://goldenvisauae.ai/','https://goldenvisauae.ai/ar','https://rakgoldenvisa.com/','https://rakgoldenvisa.com/ar','https://www.goldenvisaabudhabi.com/','https://www.goldenvisaabudhabi.com/ar/','https://brightlinktyping.com/','https://brightlinktyping.com/ar','https://familyvisauae.com/','https://familyvisauae.com/ar/','https://dubaigoldenvisa.ai/','https://dubaigoldenvisa.ai/ar/']
UA={'User-Agent':'Mozilla/5.0 bl-finalcheck'}
def get(u,body=False):
  t=time.time()
  try:
    r=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=20); d=r.read() if body else b''; return r.status,d,time.time()-t
  except urllib.error.HTTPError as e: return e.code,b'',time.time()-t
  except Exception as e: return 0,b'',time.time()-t
for s in sites:
  st,d,tm=get(s,True); host=urllib.parse.urlparse(s).netloc
  links=set()
  for h in re.findall(rb'href="([^"#]+)"',d):
    h=h.decode('utf8','ignore'); u=urllib.parse.urljoin(s,h)
    if urllib.parse.urlparse(u).netloc==host and not re.search(r'\.(css|js|png|jpe?g|webp|svg|ico|woff2?|xml|json)(\?|$)',u) and 'mailto:' not in u and 'tel:' not in u: links.add(u.split('#')[0])
  links=sorted(links)[:120]
  with cf.ThreadPoolExecutor(3) as ex: res=list(ex.map(lambda u:(u,get(u)[0]),links))
  bad=[(u,c) for u,c in res if c>=400 or c==0]
  print('  %-45s home=%s %.1fs links=%d broken=%d'%(s,st,tm,len(links),len(bad)))
  for u,c in bad[:8]: print('     !! %s %s'%(c,u))
EOF
echo "== MEMORY / DISK"; free -h | head -2; df -h / | tail -1; uptime
echo FINAL-DONE
