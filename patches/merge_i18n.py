# merge translated texts into a site's i18n folder: keys already there are kept, new ones added
import json, os, sys
src, dst = sys.argv[1], sys.argv[2]
for f in sorted(os.listdir(src)):
    if not f.endswith('.json'): continue
    new = json.load(open(os.path.join(src, f)))
    p = os.path.join(dst, f)
    old = json.load(open(p)) if os.path.exists(p) else {}
    add = {k: v for k, v in new.items() if k not in old and v}
    old.update(add)
    json.dump(old, open(p, 'w'), ensure_ascii=False)
    print(f, 'had', len(old) - len(add), 'added', len(add))
