#!/bin/bash
# More memory room for the website apps (each site serves 20 languages).
# One app at a time: restart with the new limits, wait until the site answers, then the next. pm2 save keeps it after reboots.
# heap = Node's own memory limit, restart = pm2 restarts the app only above this (well above normal use)
set -u
run() { # user app heapMB restartMB url
  local u=$1 app=$2 heap=$3 rst=$4 url=$5
  echo "== $u/$app -> heap ${heap}MB, restart at ${rst}MB"
  sudo -u $u pm2 restart "$app" --node-args="--max-old-space-size=$heap" --max-memory-restart "${rst}M" --update-env >/dev/null 2>&1 || { echo "   restart failed"; return; }
  for i in $(seq 1 40); do c=$(curl -s -o /dev/null -m 10 -w '%{http_code}' "$url"); case $c in 200|301|302|307|308) break;; esac; sleep 3; done
  echo "   answers $c after ~$((i*3))s"
  sudo -u $u pm2 save >/dev/null 2>&1
  sleep 15
}
run beautiful_peak  brightlink-next        3072 3800 https://brightlinkconsulting.ae/
run solitary_hamlet brightlink-next        3072 3800 https://brightlink.ae/en
run goldenvisauaeai goldenvisauae          3072 3800 https://goldenvisauae.ai/
run hollow_cavern   abu-dhabi-golden-visa  3072 3800 https://www.goldenvisaabudhabi.com/
run dvptest         dubaivisaportal-next   3072 3800 https://dubaivisaportal.ae/
run harmonious_rese rak-golden-visa        3072 3800 https://rakgoldenvisa.com/
run vs_test         visit-saudi            3072 3800 https://visit-saudi.ae/
run bt_typing       brightlinktyping       3072 3800 https://brightlinktyping.com/
run dgv_ai          dubaigoldenvisa        2048 2600 https://dubaigoldenvisa.ai/dgv-app/bridge.js
run app_familyvisau familyvisauae-crm      2048 2600 https://app.familyvisauae.com/
echo MEM-RAISE-DONE
