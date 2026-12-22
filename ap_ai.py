#!/usr/bin/env python3
"""Auto Publisher: the AI chosen in the admin is the one used, for the article text and for every picture.
Pictures can come from ChatGPT (OpenAI), Google Gemini or OpenRouter (many picture AIs).
"Use only the AI I chose" (on by default): no other AI steps in; off = another AI with a key takes over when the
chosen one fails, so the publisher never stops.
Usage: ap_ai.py <repo-dir>   (finds the autopublisher folder of either code family)"""
import os, re, sys

repo = sys.argv[1]
base = next(p for p in [os.path.join(repo, 'src/lib/server/ap'), os.path.join(repo, 'src/lib/autopublisher')] if os.path.isdir(p))
ui = next(p for p in [os.path.join(repo, 'src/components/ap/AutoPublisherManager.tsx'), os.path.join(repo, 'src/components/admin/AutoPublisherManager.tsx')] if os.path.isfile(p))


def edit(path, pairs):
    s = open(path).read()
    for a, b in pairs:
        if a not in s:
            raise SystemExit(f'{path}: anchor not found: {a[:80]!r}')
        s = s.replace(a, b, 1)
    open(path, 'w').write(s)


# ---------------------------------------------------------------- config
cfgp = os.path.join(base, 'config.ts')
KM = "'openai' | 'gemini' | 'kingmaker'; // kingmaker" in open(cfgp).read()
if KM:
    edit(cfgp, [
        ("    provider: 'openai' | 'gemini' | 'kingmaker'; // kingmaker = our own AI server (free)\n",
         "    provider: 'openai' | 'gemini';\n"),
        ("  next.images.coverOpenAiOnly = true;\n  // pictures come from ChatGPT (OpenAI) or from our own King Maker server; never Gemini\n  next.images.provider = next.images.provider === 'kingmaker' ? 'kingmaker' : 'openai';\n",
         "  next.images.coverOpenAiOnly = true;\n  next.images.provider = 'openai'; // all pictures come from ChatGPT only // featured images always come from ChatGPT, never another picture AI\n"),
    ])
edit(cfgp, [
    ("  writer: ProviderId;\n",
     "  writer: ProviderId;\n  onlyChosenAi: boolean; // true = only the AI chosen here writes and draws; false = another AI with a key takes over when it fails\n"),
    ("    provider: 'openai' | 'gemini';\n",
     "    provider: 'openai' | 'gemini' | 'openrouter'" + (" | 'kingmaker'; // kingmaker = our own AI server (free)\n" if KM else ";\n") + "    openrouterModel: string; // a picture model on openrouter.ai, e.g. google/gemini-2.5-flash-image\n"),
    ("  writer: 'gemini',\n", "  writer: 'gemini',\n  onlyChosenAi: true,\n"),
    ("  images: { provider: 'openai', openaiModel: 'gpt-image-2', geminiModel: 'gemini-2.5-flash-image',",
     "  images: { provider: 'openai', openaiModel: 'gpt-image-2', geminiModel: 'gemini-2.5-flash-image', openrouterModel: 'google/gemini-2.5-flash-image',"),
    ("  next.images.coverOpenAiOnly = true;\n  next.images.provider = 'openai'; // all pictures come from ChatGPT only // featured images always come from ChatGPT, never another picture AI\n",
     "  // the picture AI chosen in the admin is the one used (ChatGPT, Gemini or OpenRouter)\n"
     "  next.images.provider = (['gemini', 'openrouter', 'kingmaker'] as string[]).includes(next.images.provider) ? next.images.provider : 'openai';\n"
     "  next.images.openrouterModel = String(next.images.openrouterModel || 'google/gemini-2.5-flash-image').trim().slice(0, 120);\n"
     "  next.images.coverOpenAiOnly = false;\n"
     "  next.onlyChosenAi = next.onlyChosenAi !== false;\n"),
])

# ---------------------------------------------------------------- text: no other AI when "only the AI I chose" is on
edit(os.path.join(base, 'ai.ts'), [
    ("    if ((err.kind === 'auth' || err.kind === 'config') && !opts.provider) {",
     "    if ((err.kind === 'auth' || err.kind === 'config') && !opts.provider && cfg.onlyChosenAi === false) {"),
])

# ---------------------------------------------------------------- pictures
img = os.path.join(base, 'images.ts')
s = open(img).read()
start = s.index('export async function generateImage(')
end = s.index('async function generateWith(')
s = s[:start] + '''export async function generateImage(prompt: string, cfg: AutoConfig, reference?: Buffer | null, opts: { openaiOnly?: boolean } = {}): Promise<Buffer> {
  if (isFakeAi()) return fakeImage(prompt);
  void opts;
  // the picture AI chosen in Auto Publisher → Pictures; with "Use only the AI I chose" off, the others (with a key)
  // take over when it fails. When none can draw (no credit, wrong key) the article waits and tries again later.
  const chosen = cfg.images.provider || 'openai';
  const order = [...new Set([chosen, ...(cfg.onlyChosenAi === false ? (['openai', 'gemini', 'openrouter'] as const) : [])])] as PictureAi[];
  let last: unknown = null;
  for (const which of order) {
    try {
      return await generateWith(which, prompt, cfg, reference);
    } catch (e) {
      last = e;
      if (!(e instanceof AiError) || !(e.kind === 'quota' || e.kind === 'auth' || e.kind === 'config')) throw e;
    }
  }
  const name = PICTURE_AI_NAME[chosen as PictureAi] || chosen;
  throw new AiError('quota', `Waiting for ${name} pictures: ${String((last as Error)?.message || last).slice(0, 200)}`);
}

type PictureAi = 'openai' | 'gemini' | 'openrouter';
const PICTURE_AI_NAME: Record<PictureAi, string> = { openai: 'ChatGPT (OpenAI)', gemini: 'Google Gemini', openrouter: 'OpenRouter' };

''' + s[end:]
s = s.replace("async function generateWith(which: 'openai' | 'gemini', prompt: string, cfg: AutoConfig, reference?: Buffer | null): Promise<Buffer> {\n"
              "  const key = await providerKey(cfg, which === 'openai' ? 'openai' : 'gemini');\n"
              "  if (!key) throw new AiError('config', `No ${which === 'openai' ? 'OpenAI' : 'Gemini'} key for pictures. Add it in AI & pictures.`);\n",
              "async function generateWith(which: PictureAi, prompt: string, cfg: AutoConfig, reference?: Buffer | null): Promise<Buffer> {\n"
              "  const key = await providerKey(cfg, which);\n"
              "  if (!key) throw new AiError('config', `No ${PICTURE_AI_NAME[which]} key for pictures. Add it in AI & pictures.`);\n", 1)
if 'async function generateWith(which: PictureAi' not in s:
    raise SystemExit('images.ts: generateWith anchor not found')
s = s.replace("  return geminiPicture(key, prompt, cfg, reference);\n}\n",
              "  if (which === 'openrouter') return openRouterPicture(key, prompt, cfg, reference);\n  return geminiPicture(key, prompt, cfg, reference);\n}\n\n"
              "/** A picture from OpenRouter (one key, many picture AIs): the model chosen in Auto Publisher → Pictures. */\n"
              "async function openRouterPicture(key: string, prompt: string, cfg: AutoConfig, reference?: Buffer | null): Promise<Buffer> {\n"
              "  const model = (cfg.images.openrouterModel || 'google/gemini-2.5-flash-image').trim();\n"
              "  const content: unknown[] = [{ type: 'text', text: prompt }];\n"
              "  if (reference) content.push({ type: 'image_url', image_url: { url: `data:image/png;base64,${reference.toString('base64')}` } });\n"
              "  const j = await http('https://openrouter.ai/api/v1/chat/completions', {\n"
              "    method: 'POST',\n"
              "    headers: { Authorization: `Bearer ${key}`, 'content-type': 'application/json' },\n"
              "    body: JSON.stringify({ model, modalities: ['image', 'text'], messages: [{ role: 'user', content }] }),\n"
              "  }, 180_000, 'OpenRouter pictures');\n"
              "  const msg = j?.choices?.[0]?.message;\n"
              "  const url: string = msg?.images?.[0]?.image_url?.url || msg?.images?.[0]?.url || '';\n"
              "  const m = url.match(/^data:image\\/[a-z+]+;base64,(.+)$/i);\n"
              "  if (m) return Buffer.from(m[1], 'base64');\n"
              "  if (/^https:\\/\\//.test(url)) {\n"
              "    const r = await fetch(url, { signal: AbortSignal.timeout(60_000) });\n"
              "    if (r.ok) return Buffer.from(await r.arrayBuffer());\n"
              "  }\n"
              "  throw new AiError('bad_output', `OpenRouter model \"${model}\" did not return a picture. Choose a picture model (for example google/gemini-2.5-flash-image).`);\n"
              "}\n", 1)
if 'openRouterPicture(key, prompt' not in s:
    raise SystemExit('images.ts: geminiPicture return anchor not found')
if KM:
    for a, b in [
        ("  const order = [...new Set([chosen, ...(cfg.onlyChosenAi === false ? (['openai', 'gemini', 'openrouter'] as const)",
         "  const order = [...new Set([chosen, ...(cfg.onlyChosenAi === false ? (['openai', 'gemini', 'openrouter', 'kingmaker'] as const)"),
        ("      return await generateWith(which, prompt, cfg, reference);", "      if (which === 'kingmaker') return await kingMakerPicture(prompt, cfg);\n      return await generateWith(which, prompt, cfg, reference);"),
        ("type PictureAi = 'openai' | 'gemini' | 'openrouter';", "type PictureAi = 'openai' | 'gemini' | 'openrouter' | 'kingmaker';"),
        ("openrouter: 'OpenRouter' };", "openrouter: 'OpenRouter', kingmaker: 'King Maker' };"),
        ("async function generateWith(which: PictureAi, prompt", "async function generateWith(which: Exclude<PictureAi, 'kingmaker'>, prompt"),
    ]:
        if a not in s:
            raise SystemExit('images.ts KM anchor not found: ' + a[:60])
        s = s.replace(a, b, 1)
open(img, 'w').write(s)

# ---------------------------------------------------------------- admin screen
u = open(ui).read()
KMSEL = "value={cfg.images.provider === 'kingmaker' ? 'kingmaker' : 'openai'} onChange={(e) => patch((c) => ((c.images.provider = e.target.value), c))}>"
if KM and KMSEL in u:
    a = u.index('<select className="admin-input" ' + KMSEL)
    b = u.index('Gemini is never used for pictures.</p>', a) + len('Gemini is never used for pictures.</p>')
    u = u[:a] + '<p className="admin-input bg-gray-50 text-sm">ChatGPT (OpenAI) only, for every picture on the blog. Gemini is never used for pictures.</p>' + u[b:]
old = '<p className="admin-input bg-gray-50 text-sm">ChatGPT (OpenAI) only, for every picture on the blog. Gemini is never used for pictures.</p>'
if old not in u:
    raise SystemExit(f'{ui}: picture provider text not found')
u = u.replace(old, '''<select className="admin-input" value={cfg.images.provider || 'openai'} onChange={(e) => patch((c) => ((c.images.provider = e.target.value as typeof c.images.provider), c))}>
              <option value="openai">ChatGPT (OpenAI)</option>
              <option value="gemini">Google Gemini</option>
              <option value="openrouter">OpenRouter (many picture AIs with one key)</option>
''' + ('              <option value="kingmaker">King Maker (our own AI server, free, 3 to 5 minutes per picture)</option>\n' if KM else '') + '''            </select>
            <p className="mt-1 text-xs text-gray-500">Every picture (cover and inside the article) comes from this AI. Its key is the one under AI &amp; pictures.</p>
            {cfg.images.provider === 'openrouter' && (
              <div className="mt-3">
                <label className="admin-label">OpenRouter picture model</label>
                <input className="admin-input font-mono" value={cfg.images.openrouterModel || ''} placeholder="google/gemini-2.5-flash-image" onChange={(e) => patch((c) => ((c.images.openrouterModel = e.target.value), c))} />
              </div>
            )}
            <label className="mt-3 flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={cfg.onlyChosenAi !== false} onChange={(e) => patch((c) => ((c.onlyChosenAi = e.target.checked), c))} />
              <span><b>Use only the AI I chose</b> for the article text and the pictures. Off: when the chosen AI fails (no credit, wrong key), another AI with a key takes over so the publisher never stops.</span>
            </label>''', 1)
u = u.replace("If your account does not have this model, the publisher tries OpenAI's other picture models and then Google Gemini by itself.",
              "If your account does not have this model, the publisher tries OpenAI's other picture models.")
open(ui, 'w').write(u)
print('patched', repo)
