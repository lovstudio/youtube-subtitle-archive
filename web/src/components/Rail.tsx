import type { Video } from '../types';
import { fmtDate, fmtDur, fmtViews } from '../util';

export function Rail({
  data,
  cur,
  query,
  onSelect,
  matchCount,
}: {
  data: Video[];
  cur: number;
  query: string;
  onSelect: (i: number) => void;
  matchCount: (v: Video) => number;
}) {
  return (
    <aside className="rail">
      <div className="rail-head">
        <span>按播放量排名</span>
        <span>RANK · VIEWS</span>
      </div>
      <div>
        {data.map((r, i) => {
          const n = query ? matchCount(r) : 0;
          return (
            <div
              key={r.id}
              className={`vid${i === cur ? ' active' : ''}${query && n === 0 ? ' dim' : ''}`}
              onClick={() => onSelect(i)}
            >
              <div className="rank">{r.rank}</div>
              <div className="vt">
                <h3>{r.title}</h3>
                <div className="vmeta">
                  <span className="v">{fmtViews(r.views)} 次</span>
                  <span>{fmtDur(r.duration)}</span>
                  <span>{fmtDate(r.upload)}</span>
                </div>
                {query && (
                  <div className="badge" style={{ display: 'block' }}>
                    {n ? `★ ${n} 处命中` : '无'}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </aside>
  );
}
