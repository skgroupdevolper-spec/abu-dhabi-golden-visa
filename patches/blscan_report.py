# summary of /opt/blscan/out/<site>.jsonl: problems grouped (same cause on many pages shows once with a count)
import json, sys, collections, re
for site in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f'/opt/blscan/out/{site}.jsonl')]
    g = collections.defaultdict(list); slow = []; n = len(rows)
    for r in rows:
        for w, x in r['w'].items():
            u = r['u']
            if 'fail' in x: g[f'{w} FAIL {x["fail"][:60]}'].append(u); continue
            if x['st'] >= 400: g[f'{w} status {x["st"]}'].append(u)
            for o in x.get('over', [])[:1]: g[f'{w} sticks out: {re.sub(r" -?[0-9]+..-?[0-9]+$", "", o)}'].append(u)
            if x['sw'] > int(w) + 2 and not x.get('over'): g[f'{w} sticks out (sw {x["sw"]})'].append(u)
            for c in x.get('cut', [])[:2]: g[f'{w} cut: {re.sub(chr(34)+".*", "", c)}'].append(u)
            for i in x.get('img', [])[:1]: g[f'{w} broken picture {i.split("?")[0][-70:]}'].append(u)
            for e in x.get('err', [])[:1]: g[f'{w} script error: {e[:90]}'].append(u)
            if x.get('ms', 0) > 6000: slow.append((x['ms'], w, u))
    print(f'== {site}: {n} pages checked')
    for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))[:40]:
        print(f'  {len(v):4d}  {k[:150]}   e.g. {v[0]}')
    if slow: print('  slow (>6 s):', len(slow), 'e.g.', sorted(slow)[-1])
