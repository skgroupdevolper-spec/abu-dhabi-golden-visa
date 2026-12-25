// Page cache kept in memory instead of files under .next/cache.
// On the live server the file cache could not be updated after a save ("revalidate"), which made
// every admin save that refreshes pages fail. Memory needs no disk writes; pages are rebuilt on
// demand after a restart.
// The cache is limited by size (MAX_BYTES) as well as count (MAX): with 20 languages a page can be
// several MB, and 600 of them filled the app's memory until it stopped. Oldest entries are dropped first.
const MAX = 600;
const MAX_BYTES = 400 * 1024 * 1024;
const cache = new Map();
let bytes = 0;

/** rough size of a cached page: its text and binary parts */
function sizeOf(v, depth = 0) {
  if (v == null || depth > 4) return 0;
  if (typeof v === 'string') return v.length * 2;
  if (Buffer.isBuffer(v) || ArrayBuffer.isView(v)) return v.byteLength;
  if (v instanceof Map) { let n = 0; for (const x of v.values()) n += sizeOf(x, depth + 1); return n; }
  if (typeof v === 'object') { let n = 0; for (const k of Object.keys(v)) n += sizeOf(v[k], depth + 1); return n; }
  return 8;
}
function drop(key) {
  const v = cache.get(key);
  if (!v) return;
  bytes -= v.size || 0;
  cache.delete(key);
}

module.exports = class MemoryCacheHandler {
  constructor(options) { this.options = options; }
  async get(key) {
    const v = cache.get(key);
    if (!v) return null;
    cache.delete(key); cache.set(key, v); // most recently used last
    return v;
  }
  async set(key, data, ctx) {
    drop(key);
    let size = 0;
    try { size = sizeOf(data); } catch { size = 1024 * 1024; }
    if (size > MAX_BYTES / 4) return; // one very large page is rebuilt when asked instead of being kept
    cache.set(key, { value: data, lastModified: Date.now(), tags: (ctx && ctx.tags) || [], size });
    bytes += size;
    while (cache.size > MAX || bytes > MAX_BYTES) drop(cache.keys().next().value);
  }
  async revalidateTag(tags) {
    const list = [].concat(tags || []);
    for (const [key, v] of cache) if ((v.tags || []).some((t) => list.includes(t))) drop(key);
  }
  resetRequestCache() {}
};
