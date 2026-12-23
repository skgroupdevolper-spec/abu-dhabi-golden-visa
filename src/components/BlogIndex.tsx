import { T } from './T';
// Blog listing: category filter, featured article and image cards (admin posts and starting guides).
import { BLOG } from '@/content/blog';
import type { Locale } from '@/lib/i18n';
import type { Category, Post } from '@/lib/server/content';
import { Icon } from './Icon';
import { L } from './L';
import { coverUrl, thumb } from '@/lib/cover';

type Item = { href: string; title: string; summary: string; image?: string; cat?: string; minutes: number; date?: string; featured?: boolean };

export function BlogIndex({ locale, posts, categories, current, gone = [], views = {} }: { locale: Locale; posts: Post[]; categories: Category[]; current?: string; gone?: string[]; views?: Record<string, number> }) {
  const V = (h: string) => (views[h] ? <> · <Icon name="eye" size={14} /> {views[h].toLocaleString('en-US')}</> : null);
  const day = (d?: string) => { try { return d ? new Date(d).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Dubai' }) : ''; } catch { return ''; } };
  const D = (d?: string, s = 14) => (day(d) ? <><Icon name="calendar" size={s} /> {day(d)} · </> : null);
  const name = (slug?: string) => categories.find((c) => c.slug === slug)?.name;
  const items: Item[] = [
    ...posts.map((p) => ({ href: `/blog/${p.slug}/`, title: p.title, summary: p.summary, image: p.cover, cat: p.category, minutes: Math.max(2, Math.round(p.body.split(/\s+/).length / 220)), date: p.publishedAt, featured: p.featured })),
    ...BLOG.filter((b) => !gone.includes(b.path)).map((b) => ({ href: b.path, title: b.h1, summary: b.intro, image: b.image, cat: b.category, minutes: b.article?.minutes ?? 5 })),
  ].filter((x) => !current || x.cat === current);
  const top = items.find((x) => x.featured) ?? items[0];
  const rest = items.filter((x) => x !== top);
  const Img = ({ it, big }: { it: Item; big?: boolean }) => (
    <img decoding="async" src={thumb(it.image, big ? 1080 : 640) || coverUrl(it.title, name(it.cat))} alt={it.title} loading={big ? 'eager' : 'lazy'} />
  );
  return (
    <section className="block blog-index">
      <nav className="bi-cats" aria-label="Categories">
        <L locale={locale} href="/blog/" className={!current ? 'on' : ''}><T>{"All guides"}</T></L>
        {categories.map((c) => <L key={c.slug} locale={locale} href={`/blog/category/${c.slug}/`} className={current === c.slug ? 'on' : ''}>{c.name}</L>)}
      </nav>
      {top && (
        <L locale={locale} href={top.href} className="bi-feat">
          <div className="bi-im"><Img it={top} big /></div>
          <div className="bi-tx">
            {name(top.cat) && <span className="bi-cat">{name(top.cat)}</span>}
            <h2>{top.title}</h2>
            <p>{top.summary}</p>
            <span className="bi-meta">{D(top.date, 15)}<Icon name="clock" size={15} /> {top.minutes} min read{V(top.href)}</span>
          </div>
        </L>
      )}
      <div className="bi-grid">
        {rest.map((it) => (
          <L key={it.href} locale={locale} href={it.href} className="bi-card">
            <div className="bi-im"><Img it={it} /></div>
            <div className="bi-tx">
              {name(it.cat) && <span className="bi-cat">{name(it.cat)}</span>}
              <h3>{it.title}</h3>
              <p>{it.summary}</p>
              <span className="bi-meta">{D(it.date)}<Icon name="clock" size={14} /> {it.minutes} min read{V(it.href)}</span>
            </div>
          </L>
        ))}
      </div>
      {!items.length && <p className="muted"><T>{"No articles in this category yet."}</T></p>}
    </section>
  );
}
