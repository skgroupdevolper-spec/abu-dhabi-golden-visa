# Page check for every website: each address (sitemap) opened in a real browser on phone / tablet / desktop.
# Finds: wrong status, things sticking out of the screen, cut text (headings, buttons, menu), broken pictures,
# script errors, slow pages. Saves a picture of every problem. Runs at the lowest priority, 2 pages at a time.
# usage: blscan.py <site> [langs: all | en,ar | ...] [widths: 390,1366]
import json, os, re, sys, time, random, urllib.request, ssl
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright

SITE = sys.argv[1]
LANGS = (sys.argv[2] if len(sys.argv) > 2 else 'en,ar').split(',')
WIDTHS = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '390,1366').split(',')]
WORKERS = int(os.environ.get('WORKERS', '2'))
OUT = f'/opt/blscan/out'; SHOTS = f'/opt/blscan/shots/{SITE}'
os.makedirs(OUT, exist_ok=True); os.makedirs(SHOTS, exist_ok=True)
ALL = 'ar ru de es fr tr zh hi ur fa it pt nl pl id ja ko bn uk kk ro hu hr sk cs at'.split()
ctx = ssl.create_default_context()

def get(u):
    try:
        return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'BL-PageCheck'}), timeout=30, context=ctx).read().decode('utf8', 'replace')
    except Exception:
        return ''

def sitemap():
    base = f'https://{SITE}'
    robots = get(base + '/robots.txt')
    todo = re.findall(r'(?im)^sitemap:\s*(\S+)', robots) or [base + '/sitemap.xml']
    seen, urls = set(), []
    while todo and len(seen) < 80:
        m = todo.pop(0)
        if m in seen: continue
        seen.add(m); x = get(m)
        locs = re.findall(r'<loc>\s*([^<\s]+)\s*</loc>', x)
        if '<sitemapindex' in x: todo += locs
        else: urls += locs
    return list(dict.fromkeys(urls))

def lang_of(path):
    m = re.match(r'^/([a-z]{2})(?=/|$)', path)
    return m.group(1) if m and m.group(1) in ALL + ['en'] else 'en'

urls = sitemap()
pick = []
for u in urls:
    p = re.sub(r'^https?://[^/]+', '', u)
    l = lang_of(p)
    if 'all' in LANGS or l in LANGS: pick.append(u)
random.seed(1)
done = set()
resf = f'{OUT}/{SITE}.jsonl'
if os.path.exists(resf):
    for line in open(resf):
        try: done.add(json.loads(line)['u'])
        except Exception: pass
pick = [u for u in pick if u not in done]
print(f'{SITE}: {len(urls)} in sitemap, {len(pick)} to check ({",".join(LANGS)}; widths {WIDTHS})', flush=True)

JS = r'''(w) => {
  const out = { sw: document.scrollingElement.scrollWidth, over: [], cut: [], img: [], tiny: 0 };
  const vis = (e) => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0'; };
  // inside a box that scrolls sideways or clips on purpose (carousel, wide table, tab strip): not a fault
  const inScroller = (e) => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const ps = getComputedStyle(p); if (/auto|scroll|hidden|clip/.test(ps.overflowX)) return true; } return false; };
  const name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  if (out.sw > w + 2) {
    const all = [...document.querySelectorAll('body *')].filter((e) => vis(e) && getComputedStyle(e).position !== 'fixed' && (e.getBoundingClientRect().right > w + 2 || e.getBoundingClientRect().left < -2) && !inScroller(e));
    out.over = all.filter((e, i, a) => !a.some((o) => o !== e && o.contains(e))).slice(0, 4).map((e) => name(e) + ' ' + Math.round(e.getBoundingClientRect().left) + '..' + Math.round(e.getBoundingClientRect().right));
  }
  // the words themselves stick out of the box (a decorative shine layer sliding past the edge is not cut text)
  const textOut = (e) => { const b = e.getBoundingClientRect(); if (b.width < 3 || b.height < 3) return false; const tw = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n; while ((n = tw.nextNode())) { if (!n.nodeValue.trim()) continue; let hid = false; for (let q = n.parentElement; q && q !== e.parentElement; q = q.parentElement) { const qs = getComputedStyle(q); if (+qs.opacity === 0 || qs.visibility === 'hidden' || q.getBoundingClientRect().width < 1) { hid = true; break; } } if (hid) continue; const rg = document.createRange(); rg.selectNodeContents(n); for (const t of rg.getClientRects()) { if (t.width < 1) continue; if (t.left < b.left - 2 || t.right > b.right + 2 || t.top < b.top - 2 || t.bottom > b.bottom + 2) return true; } } return false; };
  const moving = (e) => [e, ...e.querySelectorAll('*')].slice(0, 40).some((k) => getComputedStyle(k).animationName !== 'none');
  const fixedAnc = (e) => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) if (getComputedStyle(p).position === 'fixed') return true; return false; };
  // cut text: a heading, button, link or label whose words do not fit in its box (hidden overflow)
  for (const e of document.querySelectorAll('h1,h2,h3,h4,button,a,label,.btn,nav li,th,td,p')) {
    if (!vis(e) || !e.textContent.trim()) continue;
    const s = getComputedStyle(e);
    const hidden = /hidden|clip/.test(s.overflow + s.overflowX + s.overflowY);
    if (hidden && s.textOverflow !== 'ellipsis' && !(+s.webkitLineClamp > 0) && (e.scrollWidth > e.clientWidth + 3 || e.scrollHeight > e.clientHeight + 4) && textOut(e) && !moving(e)) out.cut.push(name(e) + ' "' + e.textContent.trim().slice(0, 40) + '"');
    const r = e.getBoundingClientRect();
    if ((r.right > w + 2 || r.left < -2) && s.position !== 'fixed' && !e.closest('[aria-hidden=true]') && !inScroller(e) && !fixedAnc(e)) out.cut.push('outside: ' + name(e) + ' "' + e.textContent.trim().slice(0, 30) + '"');
  }
  out.cut = [...new Set(out.cut)].slice(0, 6);
  for (const i of document.querySelectorAll('img')) if (i.complete && i.naturalWidth === 0 && vis(i) && i.getAttribute('src') && !i.src.startsWith('data:')) out.img.push(i.currentSrc || i.src);
  out.img = [...new Set(out.img)].slice(0, 5);
  out.tiny = [...document.querySelectorAll('p,li')].filter((e) => vis(e) && e.textContent.trim().length > 30 && parseFloat(getComputedStyle(e).fontSize) < 11).length;
  out.dir = document.documentElement.dir || getComputedStyle(document.body).direction;
  out.lang = document.documentElement.lang;
  return out;
}'''

def run(chunk, wid):
    res = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage'])
        for w in WIDTHS:
            pass
        ctxs = {w: b.new_context(viewport={'width': w, 'height': 900}, is_mobile=w < 600, has_touch=w < 600, device_scale_factor=1, user_agent=('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1 BLPageCheck' if w < 600 else 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Safari/537.36 BLPageCheck')) for w in WIDTHS}
        for c in ctxs.values():
            # no video, no outside trackers/maps (only the website itself is checked)
            c.route(re.compile(r'.*\.(mp4|webm|mov)(\?.*)?$'), lambda r: r.abort())
            c.route(re.compile(r'https?://(www\.)?(google-analytics|googletagmanager|connect\.facebook|maps\.googleapis|maps\.google|www\.youtube|static\.cloudflareinsights)\..*'), lambda r: r.abort())
        for u in chunk:
            row = {'u': u, 'w': {}}
            for w, c in ctxs.items():
                pg = c.new_page()
                errs = []
                pg.on('pageerror', lambda e, errs=errs: errs.append(str(e)[:160]))
                t0 = time.time()
                try:
                    resp = pg.goto(u, wait_until='domcontentloaded', timeout=30000)
                    st = resp.status if resp else 0
                    try: pg.wait_for_load_state('load', timeout=15000)
                    except Exception: pass
                    ms = int((time.time() - t0) * 1000)
                    # scroll down so pictures that load on scroll are loaded too
                    pg.evaluate('async () => { for (let y = 0; y < document.body.scrollHeight; y += 700) { window.scrollTo(0, y); await new Promise(r => setTimeout(r, 60)); } window.scrollTo(0, 0); }')
                    pg.wait_for_timeout(500)
                    r = pg.evaluate(JS, w)
                    r.update({'st': st, 'ms': ms, 'err': errs[:3]})
                    bad = st >= 400 or r['sw'] > w + 2 or r['cut'] or r['img'] or errs
                    if bad:
                        f = f"{SHOTS}/{re.sub(r'[^a-z0-9]+', '_', u.split('//', 1)[1].lower())[:120]}_{w}.png"
                        try: pg.screenshot(path=f, full_page=False)
                        except Exception: pass
                        r['shot'] = f
                    row['w'][w] = r
                except Exception as e:
                    row['w'][w] = {'fail': str(e)[:120], 'ms': int((time.time() - t0) * 1000)}
                pg.close()
            res.append(row)
            with open(resf, 'a') as fh: fh.write(json.dumps(row, ensure_ascii=False) + '\n')
        b.close()
    return len(res)

chunks = [pick[i::WORKERS] for i in range(WORKERS)]
with ThreadPoolExecutor(WORKERS) as ex:
    n = sum(ex.map(run, chunks, range(WORKERS)))
print(f'{SITE}: checked {n}', flush=True)
