# Protection against floods: the visitor's real address behind Cloudflare, and a limit per address
# (20 requests a second with a burst of 100, 40 at the same time). One address sending too much gets "429 wait";
# everyone else and the website keep working. The server itself (127.0.0.1, its own address) is not limited.
import os, subprocess, sys, time
CONF = '/etc/nginx/conf.d/bl-protect.conf'
CF4 = '173.245.48.0/20 103.21.244.0/22 103.22.200.0/22 103.31.4.0/22 141.101.64.0/18 108.162.192.0/18 190.93.240.0/20 188.114.96.0/20 197.234.240.0/22 198.41.128.0/17 162.158.0.0/15 104.16.0.0/13 104.24.0.0/14 172.64.0.0/13 131.0.72.0/22'.split()
CF6 = '2400:cb00::/32 2606:4700::/32 2803:f800::/32 2405:b500::/32 2405:8100::/32 2a06:98c0::/29 2c0f:f248::/32'.split()
conf = '# bl-protect: real visitor address behind Cloudflare + a fair limit per address\n'
conf += ''.join(f'set_real_ip_from {r};\n' for r in CF4 + CF6)
conf += 'real_ip_header CF-Connecting-IP;\n'
conf += 'geo $bl_trusted { default 0; 127.0.0.1 1; ::1 1; 72.60.235.161 1; }\n'
conf += 'map $bl_trusted $bl_limit_key { 1 ""; default $binary_remote_addr; }\n'
conf += 'limit_req_zone $bl_limit_key zone=blreq:20m rate=20r/s;\n'
conf += 'limit_conn_zone $bl_limit_key zone=blconn:20m;\n'
conf += 'limit_req_status 429;\nlimit_conn_status 429;\n'
snip = '/etc/nginx/snippets/bl-microcache.conf'
s = open(snip).read()
backup = {snip: s}
existed = os.path.exists(CONF)
if existed: backup[CONF] = open(CONF).read()
open(CONF, 'w').write(conf)
if 'zone=blreq' not in s:
    open(snip, 'w').write(s.rstrip('\n') + '\n# one address sending too much waits (429); everyone else keeps working\nlimit_req zone=blreq burst=100 nodelay;\nlimit_conn blconn 40;\n')
r = subprocess.run(['nginx', '-t'], capture_output=True, text=True)
if r.returncode != 0:
    for p, t in backup.items(): open(p, 'w').write(t)
    if not existed: os.remove(CONF)
    print('NGINX TEST FAILED, everything put back:\n' + r.stderr[-800:]); sys.exit(1)
subprocess.run(['systemctl', 'reload', 'nginx'])
os.makedirs('/root/nginx-bak', exist_ok=True)
st = time.strftime('%Y%m%d%H%M%S')
for p, t in backup.items(): open(f'/root/nginx-bak/{os.path.basename(p)}.{st}', 'w').write(t)
print('OK protection on')
