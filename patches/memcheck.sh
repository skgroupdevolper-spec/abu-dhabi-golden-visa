#!/bin/bash
# each app: where it runs, its memory limit and how it was started (ecosystem file or command)
for u in $(ls /home); do [ -d /home/$u/.pm2 ] || continue
  sudo -u $u pm2 jlist 2>/dev/null | python3 -c "
import json,sys
for p in json.load(sys.stdin):
    e=p['pm2_env']
    print('$u', p['name'], '| cwd', e.get('pm_cwd'), '| limit', (e.get('max_memory_restart') or 0)//1048576, 'MB | now', p['monit']['memory']//1048576, 'MB | node_args', e.get('node_args'), '| script', e.get('pm_exec_path'))"
done
for d in /var/www/*/ /home/blvault/app/; do ls $d/ecosystem*.js $d/ecosystem*.cjs $d/ecosystem*.json 2>/dev/null; done
