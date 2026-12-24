# For each site: a few blog posts (from the sitemap) in every language -> status, <html lang>, final address.
import re, urllib.request, ssl, random, collections
SITES = {'brightlink.ae': '/en', 'brightlinkconsulting.ae': '/en', 'dubaivisaportal.ae': '', 'visit-saudi.ae': '', 'goldenvisauae.ai': '',
         'rakgoldenvisa.com': '', 'www.goldenvisaabudhabi.com': '', 'brightlinktyping.com': '', 'familyvisauae.com': '', 'dubaigoldenvisa.ai': ''}
LANGS = 'ar ru de es fr tr zh hi ur fa it pt nl pl id ja ko bn uk kk'.split()
ctx = ssl.create_default_context()
def get(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25, context=ctx)
        return r.status, r.geturl(), r.read().decode('utf8', 'replace')
    except urllib.error.HTTPError as e: return e.code, u, ''
    except Exception as e: return 0, u, ''
for s, enpre in SITES.items():
    base = 'https://' + s
    _, _, robots = get(base + '/robots.txt')
    maps = re.findall(r'(?im)^sitemap:\s*(\S+)', robots) or [base + '/sitemap.xml']
    urls, todo, seen = [], list(maps), set()
    while todo and len(seen) < 25:
        m = todo.pop(0)
        if m in seen: continue
        seen.add(m); _, _, x = get(m)
        locs = re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', x)
        if '<sitemapindex' in x: todo += locs
        else: urls += locs
    paths = set()
    for u in urls:
        p = re.sub(r'^https?://[^/]+', '', u)
        p = re.sub(r'^/(en|' + '|'.join(LANGS) + r')(?=/|$)', '', p)
        if re.search(r'/(blog|articles|guides|insights|news)/[^/]+', p): paths.add(p)
    sample = random.sample(sorted(paths), min(3, len(paths)))
    bad = collections.Counter(); ex = {}
    for p in sample:
        for l in LANGS:
            u = base + '/' + l + p
            c, final, h = get(u)
            lang = (re.search(r'<html[^>]*\blang="([^"]*)"', h) or [None, '?'])[1]
            prob = None
            if c != 200: prob = f'status {c}'
            elif re.sub(r'^https?://[^/]+', '', final).count('/' + l + '/') > 1: prob = 'double prefix'
            elif lang.split('-')[0] != l: prob = f'lang={lang}'
            elif re.search(r'(page not found|404)', (re.search(r'<title>([^<]*)', h) or [None, ''])[1], re.I): prob = 'not-found page'
            if prob: bad[prob] += 1; ex.setdefault(prob, u)
    print(f'== {s}: {len(paths)} posts, checked {len(sample)} x {len(LANGS)} languages ->', dict(bad) or 'OK')
    for k, v in ex.items(): print('   e.g.', k, v)
