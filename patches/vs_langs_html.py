# Visit Saudi: adds Persian, Dutch, Japanese, Korean, Bengali, Ukrainian, Kazakh to every page's language list
# and to the page script (right-to-left for Persian). Run in the website folder. Safe to run twice.
import os, re
NEW = [('fa', 'ir', 'فارسی', 'Persian'), ('nl', 'nl', 'Nederlands', 'Dutch'), ('ja', 'jp', '日本語', 'Japanese'),
       ('ko', 'kr', '한국어', 'Korean'), ('bn', 'bd', 'বাংলা', 'Bengali'), ('uk', 'ua', 'Українська', 'Ukrainian'), ('kk', 'kz', 'Қазақша', 'Kazakh')]
opt = lambda c, f, n, e: f'<button type="button" class="dd-opt" data-lang="{c}" role="option"><img class="dd-flag" src="https://flagcdn.com/w80/{f}.png" alt="" loading="lazy"><span class="dd-name">{n}</span><span class="dd-sub">{e}</span></button>'
rx = re.compile(r'(<button type="button" class="dd-opt" data-lang="id"[\s\S]*?</button>)')
n = 0
for root, _, files in os.walk('site/public'):
    for fn in files:
        if not fn.endswith('.html'): continue
        p = os.path.join(root, fn); s = open(p, encoding='utf8').read()
        if 'data-lang="kk"' in s or not rx.search(s): continue
        s = rx.sub(lambda m: m.group(1) + ''.join(opt(*x) for x in NEW), s, count=1)
        open(p, 'w', encoding='utf8').write(s); n += 1
print('pages', n)
p = 'site/public/assets/js/app.js'; s = open(p, encoding='utf8').read()
if 'kk:1' not in s:
    s = s.replace('var RTL_LANGS={ar:1,ur:1};', 'var RTL_LANGS={ar:1,ur:1,fa:1};', 1)
    s = s.replace("cs:1,id:1};", "cs:1,id:1,fa:1,nl:1,ja:1,ko:1,bn:1,uk:1,kk:1};", 1)
    s = s.replace("id:'Indonesia'};", "id:'Indonesia',fa:'فارسی',nl:'Nederlands',ja:'日本語',ko:'한국어',bn:'বাংলা',uk:'Українська',kk:'Қазақша'};", 1)
    open(p, 'w', encoding='utf8').write(s); print('app.js updated')
# new script version on every page, so visitors get the new language list at once
import hashlib, glob
v = hashlib.md5(open('site/public/assets/js/app.js', 'rb').read()).hexdigest()[:8]
m = 0
for root, _, files in os.walk('site/public'):
    for fn in files:
        if not fn.endswith('.html'): continue
        p = os.path.join(root, fn); s = open(p, encoding='utf8').read()
        t = re.sub(r'app\.js\?v=[0-9a-zA-Z]+', 'app.js?v=' + v, s)
        if t != s: open(p, 'w', encoding='utf8').write(t); m += 1
print('script version', v, 'pages', m)
