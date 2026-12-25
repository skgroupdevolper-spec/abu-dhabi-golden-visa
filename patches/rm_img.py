#!/usr/bin/env python3
"""Takes a picture that was never uploaded out of the article texts in a site's SQLite database.
Usage: rm_img.py <db file> <picture file name> [--apply]
Without --apply it only shows what it would change. With --apply it first copies the database to <db>.bak-<time>."""
import sqlite3, sys, re, shutil, time

db, name = sys.argv[1], sys.argv[2]
apply = '--apply' in sys.argv
n = re.escape(name)
pats = [
    re.compile(r'<p>\s*<img\b[^>]*' + n + r'[^>]*>\s*</p>', re.I),          # <p><img ...></p>
    re.compile(r'<div>\s*<img\b[^>]*' + n + r'[^>]*>\s*</div>', re.I),      # <div><img ...></div>
    re.compile(r'<figure\b[^>]*>\s*<img\b[^>]*' + n + r'[^>]*>[\s\S]{0,400}?</figure>', re.I),
    re.compile(r'<img\b[^>]*' + n + r'[^>]*>', re.I),                       # a bare <img>
    re.compile(r'!\[[^\]]*\]\([^)]*' + n + r'[^)]*\)'),                     # markdown picture
]

def clean(v):
    out = v
    for p in pats:
        out = p.sub('', out)
    return out

if apply:
    bak = db + '.bak-' + time.strftime('%Y%m%d-%H%M%S')
    shutil.copy2(db, bak)
    print('backup:', bak)
con = sqlite3.connect(db)
total = 0
for (t,) in con.execute("select name from sqlite_master where type='table'"):
    cols = [r[1] for r in con.execute(f'pragma table_info("{t}")') if (r[2] or '').upper() in ('TEXT', '') or 'CHAR' in (r[2] or '').upper()]
    pk = [r[1] for r in con.execute(f'pragma table_info("{t}")') if r[5]] or ['rowid']
    for c in cols:
        rows = con.execute(f'select {",".join(chr(34)+k+chr(34) for k in pk)}, "{c}" from "{t}" where "{c}" like ?', ('%' + name + '%',)).fetchall()
        for r in rows:
            key, val = r[:-1], r[-1]
            if not isinstance(val, str):
                continue
            new = clean(val)
            left = new.count(name)
            print(f'{t}.{c} {dict(zip(pk, key))}: {val.count(name)} -> {left} (length {len(val)} -> {len(new)})')
            if new != val:
                total += 1
                if apply:
                    con.execute(f'update "{t}" set "{c}"=? where ' + ' and '.join(f'"{k}"=?' for k in pk), (new, *key))
if apply:
    con.commit()
print('changed fields:', total, '(applied)' if apply else '(dry run)')
