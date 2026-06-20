export const fmtViews = (v: number): string =>
  v >= 1e6
    ? `${(v / 1e6).toFixed(1).replace(/\.0$/, '')}M`
    : v >= 1e3
      ? `${Math.round(v / 1e3)}K`
      : `${v}`;

export const fmtDur = (s: number): string => {
  const m = Math.floor(s / 60);
  const x = s % 60;
  return `${m}:${String(x).padStart(2, '0')}`;
};

export const fmtDate = (d: string): string =>
  d && d.length === 8 ? `${d.slice(0, 4)}.${d.slice(4, 6)}` : '—';

export const isMusic = (text: string): boolean => /^\[.*\]$/.test(text);

/** Split text into segments around a (case-insensitive) query for highlighting. */
export function highlightParts(text: string, query: string): { s: string; hit: boolean }[] {
  if (!query) return [{ s: text, hit: false }];
  const re = new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'ig');
  return text
    .split(re)
    .filter((p) => p !== '')
    .map((p) => ({ s: p, hit: p.toLowerCase() === query.toLowerCase() }));
}
