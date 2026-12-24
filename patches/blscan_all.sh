#!/bin/bash
# all websites one after another at the lowest priority (CPU and disk), English + Arabic, phone + tablet + desktop
cd /opt/blscan
for s in brightlinkconsulting.ae brightlink.ae dubaivisaportal.ae visit-saudi.ae goldenvisauae.ai rakgoldenvisa.com www.goldenvisaabudhabi.com brightlinktyping.com familyvisauae.com; do
  WORKERS=${WORKERS:-3} nice -n 19 ionice -c3 /opt/blscan/venv/bin/python /opt/blscan/blscan.py $s ${LANGS:-en,ar} ${WIDTHS:-390,768,1366}
done
echo ALL-SCANNED
