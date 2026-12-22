
const PAR = Math.max(1, Math.min(4, Number(process.argv[2]) || 3));
const stateFile = path.join(SRC, 'content', 'languages.json');
const readState = () => { try { return { live: [], ...JSON.parse(fs.readFileSync(stateFile, 'utf8')) }; } catch { return { live: [] }; } };
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);
const todo = (l) => pages().filter((p) => p.translate !== false).filter((x) => {
  if (x.id === 'insights') return insightsStatus(SRC, l.code) !== 'done';
  try { return pageStatus(JSON.parse(fs.readFileSync(contentPath(x.file), 'utf8')), readOverlay(l.code, x.file), x, undefined, readSources(l.code, x.file)) !== 'done'; }
  catch { return false; }
});
const fails = {};
async function doLang(l) {
  for (;;) {
    if (readState().live.includes(l.code)) return log(l.code, 'live');
    const list = todo(l).filter((p) => (fails[`${l.code}:${p.id}`] || 0) < 3);
    if (!list.length) return log(l.code, 'all pages done (the admin publishes it)');
    const pg = list[list.length - 1]; // from the end, the admin works from the front of the page list
    const key = `${l.code}:${pg.id}`;
    try {
      if (pg.id === 'insights') await translateAllPosts(SRC, l.code, l.name, { overwrite: false });
      else {
        let backedUp = false;
        await translatePage({ english: JSON.parse(fs.readFileSync(contentPath(pg.file), 'utf8')), overlay: readOverlay(l.code, pg.file), entry: pg, lang: l.code, languageName: l.name, overwrite: false, sources: readSources(l.code, pg.file),
          save: (data, sources) => { if (!backedUp) backupOverlay(l.code, pg); backedUp = true; writeOverlay(l.code, pg, data); if (sources) writeSources(l.code, pg.file, sources); } });
      }
      log(l.code, pg.id, 'ok', `${todo(l).length} left`);
    } catch (e) {
      fails[key] = (fails[key] || 0) + 1;
      log(l.code, pg.id, 'error', String(e?.message || e).slice(0, 160));
      await new Promise((r) => setTimeout(r, 20_000));
    }
  }
}
const live = readState().live;
// the languages the admin does not reach first: from the end of the list, skipping its current one (the first)
const langs = i18n().locales.filter((l) => l.auto && !l.enabled && !live.includes(l.code)).filter((l) => todo(l).length);
const mine = langs.slice(1).reverse();
log('worker languages:', mine.map((l) => l.code).join(' '), 'parallel', PAR);
let i = 0;
await Promise.all(Array.from({ length: PAR }, async () => { while (i < mine.length) await doLang(mine[i++]); }));
log('WORKER-DONE');
