import re, sys
def fix_translate(p):
    s = open(p).read()
    if 'paidDownUntil' in s: print(p, 'already'); return
    m = re.search(r"(    if \(cfg\.provider === 'gemini'\) translated = await geminiMany[\s\S]*?\n)    else translated = await googleMany\(todo, localeInfo\(locale\)\.google\);\n", s)
    assert m, 'texts block'
    block = m.group(0)
    inner = '      ' + block.replace('\n    ', '\n      ').lstrip(' ')
    s = s.replace(block, "    try {\n      if (cfg.provider !== 'google' && Date.now() < paidDownUntil) throw new Error('paid engine failed a moment ago');\n" + inner +
        "    } catch (e) {\n      // the paid engine failed (no credit, limit, network): Google (free) translates instead, so posts are never left in English\n"
        "      if (cfg.provider === 'google') throw e;\n      paidDownUntil = Date.now() + 10 * 60_000;\n"
        "      console.warn('[translate] ' + cfg.provider + ' failed, using Google:', String((e as Error)?.message || e).slice(0, 160));\n"
        "      translated = await googleMany(todo, localeInfo(locale).google);\n    }\n")
    m = re.search(r"  if \(cfg\.provider === 'claude' \|\| cfg\.provider === 'deepl'[^\n]*\{\n([\s\S]*?)    await memSet\(locale, \[\[html, out\]\]\);\n    return out;\n  \}\n", s)
    assert m, 'html block'
    head = m.group(0).split('\n')[0]
    body = '\n'.join(('  ' + l if l.strip() else l) for l in m.group(1).split('\n'))
    s = s.replace(m.group(0), head + "\n    try {\n      if (Date.now() < paidDownUntil) throw new Error('paid engine failed a moment ago');\n" + body.rstrip(' ') +
        "      await memSet(locale, [[html, out]]);\n      return out;\n    } catch (e) {\n      // the paid engine failed: Google (free) below translates the HTML instead\n"
        "      paidDownUntil = Date.now() + 10 * 60_000;\n      console.warn('[translate] ' + cfg.provider + ' failed, using Google:', String((e as Error)?.message || e).slice(0, 160));\n    }\n  }\n")
    k = "export async function translateTexts("
    assert s.count(k) == 1
    s = s.replace(k, "/** After the paid engine fails (no credit…), Google is used for 10 minutes without asking it again. */\nlet paidDownUntil = 0;\n\n" + k)
    open(p, 'w').write(s); print(p, 'fixed')
for p in sys.argv[1:]: fix_translate(p)
