# Full scan: every sitemap address of every site (all languages): status, <html lang>, noindex, English share,
# soft "not found" pages; plus broken internal links and images on a sample, SSL expiry. Output: /root/fullscan/<site>.txt + summary.
import re, ssl, socket, json, os, sys, random, html as H, collections, urllib.request, urllib.parse, datetime
from concurrent.futures import ThreadPoolExecutor
SITES = sys.argv[1:] or ['brightlink.ae','brightlinkconsulting.ae','dubaivisaportal.ae','visit-saudi.ae','goldenvisauae.ai','rakgoldenvisa.com',
         'www.goldenvisaabudhabi.com','brightlinktyping.com','familyvisauae.com','dubaigoldenvisa.ai']
OUT = '/root/fullscan'; os.makedirs(OUT, exist_ok=True)
CTX = ssl.create_default_context()
UA = {'User-Agent': 'Mozilla/5.0 (compatible; BLScan/1.0)'}
LATIN = {'en','it','pt','nl','pl','id','de','es','fr','tr','ro','hu','hr','sk','cs','uk','ru','kk'}
def get(u, body=True, t=30):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA, method='GET' if body else 'HEAD'), timeout=t, context=CTX)
        return r.status, r.geturl(), (r.read(3_000_000).decode('utf8', 'replace') if body else ''), dict(r.headers)
    except urllib.error.HTTPError as e: return e.code, u, '', {}
    except Exception as e: return 0, u, str(e)[:80], {}
def text(h):
    h = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    m = re.search(r'(?is)<main\b.*?</main>', h); h = m.group(0) if m else h
    return H.unescape(re.sub(r'<[^>]+>', ' ', h))
def english_share(t):
    w = t.split()
    if not w: return 0
    e = [x for x in w if re.fullmatch(r"[A-Za-z][a-z]{3,}", x) and x.lower() in COMMON]
    return round(100 * len(e) / len(w))
# common English words (names like Dubai/Golden are left out on purpose)
COMMON = set('''with your that this from have will what when they their which about more also into there other than then only
some these most must need make like very after before where while would could should between every through under over just
each been were does need because business company visa apply application process required documents residence family
sponsor years year days months price cost fees total guide steps step free contact services service work working permit
check status renewal entry single multiple tourist transit approved approval online office team call today read more
learn help question questions answer answers update updated please email phone send request quote book booking processing'''.split())
def sitemap_urls(base):
    _, _, robots, _ = get(base + '/robots.txt')
    todo = re.findall(r'(?im)^sitemap:\s*(\S+)', robots) or [base + '/sitemap.xml']
    seen, urls = set(), []
    while todo and len(seen) < 80:
        m = todo.pop(0)
        if m in seen: continue
        seen.add(m); _, _, x, _ = get(m)
        locs = [H.unescape(l) for l in re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', x)]
        if '<sitemapindex' in x: todo += locs
        else: urls += locs
    return list(dict.fromkeys(urls))
def lang_of(path):
    m = re.match(r'^/([a-z]{2})(?=/|$)', path)
    return m.group(1) if m else 'en'
def check(u):
    c, final, h, hd = get(u)
    p = urllib.parse.urlparse(u).path
    want = lang_of(p)
    r = {'u': u, 'c': c}
    if c != 200: return r
    if urllib.parse.urlparse(final).path.rstrip('/') != p.rstrip('/'): r['moved'] = final
    tag = (re.search(r'<html[^>]*\blang="([^"]*)"', h) or [None, ''])[1].split('-')[0].lower()
    if tag != want and not (want == 'en' and tag in ('', 'en')): r['lang'] = tag or '-'
    if re.search(r'<meta[^>]+name="robots"[^>]+noindex', h, re.I) or 'noindex' in hd.get('X-Robots-Tag', ''): r['noindex'] = 1
    title = (re.search(r'(?is)<title>(.*?)</title>', h) or [None, ''])[1]
    if re.search(r'not found|404|introuvable|غير موجود|nicht gefunden', title, re.I) or re.search(r'(?i)<h1[^>]*>[^<]*(page not found|article not found|not found)', h): r['soft404'] = 1
    if want != 'en':
        s = english_share(text(h))
        if s >= 12: r['en'] = s
    if not title.strip(): r['notitle'] = 1
    r['h'] = h
    return r
def links_and_images(base, pages):
    host = urllib.parse.urlparse(base).netloc
    found = collections.defaultdict(set)
    for pg in pages:
        h = pg.get('h', '')
        for a in re.findall(r'(?i)<a\b[^>]*href="([^"#]+)"', h):
            a = H.unescape(a)
            if a.startswith(('mailto:', 'tel:', 'javascript:', 'https://wa.me', 'whatsapp:')): continue
            full = urllib.parse.urljoin(pg['u'], a)
            if urllib.parse.urlparse(full).netloc == host: found['link:' + full.split('#')[0]].add(pg['u'])
        for s in re.findall(r'(?i)<img\b[^>]*\bsrc="([^"]+)"', h):
            if s.startswith('data:'): continue
            full = urllib.parse.urljoin(pg['u'], H.unescape(s))
            if urllib.parse.urlparse(full).netloc == host: found['img:' + full].add(pg['u'])
    return found
def ssl_days(host):
    try:
        with socket.create_connection((host, 443), timeout=10) as s:
            with CTX.wrap_socket(s, server_hostname=host) as t:
                na = t.getpeercert()['notAfter']
        return (datetime.datetime.strptime(na, '%b %d %H:%M:%S %Y %Z') - datetime.datetime.utcnow()).days
    except Exception as e: return str(e)[:40]
summary = []
for site in SITES:
    base = 'https://' + site
    urls = sitemap_urls(base)
    if len(urls) > 6000: urls = random.sample(urls, 6000)
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(check, urls))
    ok = [r for r in res if r.get('c') == 200]
    sample = random.sample(ok, min(60, len(ok)))
    targets = links_and_images(base, sample)
    def head(k):
        u = k.split(':', 1)[1]
        c = get(u, body=False, t=20)[0]
        if c in (405, 0): c = get(u, t=20)[0]
        return k, c
    with ThreadPoolExecutor(8) as ex: lk = list(ex.map(head, list(targets)[:1500]))
    broken = [(k, c, sorted(targets[k])[:2]) for k, c in lk if c >= 400 or c == 0]
    cnt = collections.Counter()
    with open(f'{OUT}/{site}.txt', 'w') as f:
        for r in res:
            probs = [k for k in ('lang', 'noindex', 'soft404', 'en', 'moved', 'notitle') if k in r]
            if r.get('c') != 200: probs = ['status%s' % r.get('c')]
            for p in probs: cnt[p] += 1
            if probs: f.write(' '.join(f'{p}={r.get(p, "")}' if p in ('lang','en','moved') else p for p in probs) + '  ' + r['u'] + '\n')
        for k, c, src in broken: f.write(f'BROKEN {c} {k}  on {src}\n'); cnt['broken_' + k.split(":")[0]] += 1
    line = f'{site}: {len(urls)} addresses, ssl {ssl_days(site)} days | ' + ', '.join(f'{k}:{v}' for k, v in sorted(cnt.items())) 
    summary.append(line); print(line, flush=True)
open(f'{OUT}/SUMMARY.txt', 'w').write('\n'.join(summary) + '\n')
print('SCAN DONE')
