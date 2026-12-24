#!/bin/bash
# usage: apply_i18n.sh <folder in brightlink-next> <site dir> [langs for progress.json]
# brings the translated files from the brightlink-next repo (via /var/www/brightlink.ae) and merges them into <site dir>/site/i18n
set -e
SRC=$1; SITE=$2; shift 2
B=/var/www/brightlink.ae; OB=$(stat -c %U $B)
rm -rf /tmp/tri && mkdir -p /tmp/tri
sudo -u $OB git -C $B fetch -q origin main
sudo -u $OB git -C $B archive FETCH_HEAD $SRC | tar -x -C /tmp/tri
# the English texts (for the progress of each language): STR=<path in the repo>
if [ -n "$STR" ]; then sudo -u $OB git -C $B show FETCH_HEAD:$STR > /tmp/tri_strings.json; chmod 644 /tmp/tri_strings.json; fi
chmod -R a+rX /tmp/tri
OS=$(stat -c %U $SITE)
sudo -u $OS mkdir -p $SITE/site/i18n
sudo -u $OS python3 /usr/local/bin/merge_i18n.py /tmp/tri/$SRC $SITE/site/i18n
if [ $# -gt 0 ]; then
  sudo -u $OS python3 - "$SITE/site/i18n" "$@" <<'P'
import json, os, sys
d = sys.argv[1]; langs = sys.argv[2:]
p = os.path.join(d, 'progress.json')
pr = json.load(open(p)) if os.path.exists(p) else {}
en = json.load(open('/tmp/tri_strings.json')) if os.path.exists('/tmp/tri_strings.json') else None
for l in langs:
    f = os.path.join(d, l + '.json')
    n = len(json.load(open(f))) if os.path.exists(f) else 0
    pr[l] = round(min(1, n / len(en)), 3) if en else pr.get(l, 0)
    print('progress', l, pr[l])
json.dump(pr, open(p, 'w'))
P
fi
echo APPLIED $SRC
