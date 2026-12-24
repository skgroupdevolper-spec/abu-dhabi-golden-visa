# Sitemap / indexing check for every site: robots.txt, sitemap URLs per language, hreflang, noindex, status of a sample.
import re, urllib.request, collections, random, ssl
SITES = ['brightlink.ae','brightlinkconsulting.ae','dubaivisaportal.ae','visit-saudi.ae','goldenvisauae.ai','rakgoldenvisa.com',
         'www.goldenvisaabudhabi.com','brightlinktyping.com','dubaigoldenvisa.ai','familyvisauae.com']
LANGS = 'ar ru de es fr tr zh hi ur fa it pt nl pl id ja ko bn uk kk'.split()
ctx = ssl.create_default_context()
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (compatible; Googlebot/2.1)'}), timeout=25, context=ctx)
        return r.status, r.read().decode('utf8', 'replace'), dict(r.headers)
    except urllib.error.HTTPError as e: return e.code, '', {}
    except Exception as e: return 0, str(e), {}
for s in SITES:
    base = 'https://' + s
    st, robots, _ = get(base + '/robots.txt')
    maps = re.findall(r'(?im)^sitemap:\s*(\S+)', robots) or [base + '/sitemap.xml']
    urls, seen, todo = [], set(), list(maps)
    alt = 0
    while todo and len(seen) < 60:
        m = todo.pop(0)
        if m in seen: continue
        seen.add(m)
        c, x, _ = get(m)
        locs = re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', x)
        alt += len(re.findall(r'hreflang=', x))
        if '<sitemapindex' in x: todo += locs
        else: urls += locs
    by = collections.Counter()
    for u in urls:
        p = re.sub(r'^https?://[^/]+', '', u)
        m = re.match(r'^/([a-z]{2})(/|$)', p)
        by[m.group(1) if m and m.group(1) in LANGS + ['en'] else 'root'] += 1
    missing = [l for l in LANGS if not by.get(l)]
    print(f'== {s}  robots {st}  maps {len(seen)}  urls {len(urls)}  hreflang {alt}')
    print('   per lang:', ' '.join(f'{k}:{v}' for k, v in sorted(by.items())))
    print('   langs missing in sitemap:', ' '.join(missing) or '-')
    if re.search(r'(?im)^disallow:\s*/\s*$', robots): print('   !! robots disallows everything')
    bad = []
    for u in random.sample(urls, min(12, len(urls))):
        c, h, hd = get(u)
        ni = 'noindex' in (hd.get('X-Robots-Tag', '') + ' '.join(re.findall(r'<meta[^>]+robots[^>]+>', h[:20000])).lower())
        can = (re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', h) or [None, ''])[1]
        if c != 200 or ni or (can and can.rstrip('/') != u.rstrip('/')): bad.append(f'{c}{" noindex" if ni else ""} {u} canon={can}')
    for b in bad: print('   !!', b[:200])
