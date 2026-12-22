/** Link to the automatic cover picture for an article or page (gold style with the title). */
export function coverUrl(title: string, category?: string) {
  return `/api/cover/?t=${encodeURIComponent(title.slice(0, 110))}${category ? `&c=${encodeURIComponent(category.slice(0, 40))}` : ''}`;
}

/** A smaller copy of a website picture for a thumbnail or card, made by the site's image optimizer (AVIF/WebP).
 *  A 1.7 MB cover shown at 72 px became 4 KB. Outside pictures, SVGs and data: addresses stay as they are.
 *  w must be one of the optimizer's sizes: 256, 384, 640, 828, 1080, 1200. */
export function thumb(src: string | undefined | null, w: 256 | 384 | 640 | 828 | 1080 | 1200): string | undefined {
  if (!src) return undefined;
  if (!src.startsWith('/') || src.startsWith('//') || /\.svg(\?|$)/i.test(src) || src.startsWith('/_next/')) return src;
  return `/_next/image/?url=${encodeURIComponent(src)}&w=${w}&q=72`;
}
