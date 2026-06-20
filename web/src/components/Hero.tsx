import type { Video } from '../types';
import { fmtDur } from '../util';

export function Hero({ video, onCopy }: { video: Video; onCopy: () => void }) {
  return (
    <section className="hero">
      <div className="hero-bg" style={{ backgroundImage: `url('${video.thumb}')` }} />
      <div className="hero-in">
        <div className="kicker">
          <span className="no">NO.{video.rank}</span>
          <span>{video.auto ? '自动字幕 · AUTO' : '人工字幕 · MANUAL'}</span>
        </div>
        <h1 className="htitle">{video.title}</h1>
        <div className="hstats">
          <div className="stat">
            <b>{video.views.toLocaleString()}</b>
            <span>Views</span>
          </div>
          <div className="stat">
            <b>{fmtDur(video.duration)}</b>
            <span>Length</span>
          </div>
          <div className="stat">
            <b>{video.lines.length}</b>
            <span>Lines</span>
          </div>
          <div className="stat">
            <b>{video.wordCount}</b>
            <span>Words</span>
          </div>
          <div className="acts">
            <button className="btn" onClick={onCopy}>
              ⎘ 复制全文
            </button>
            <a
              className="btn solid"
              href={`https://youtu.be/${video.id}`}
              target="_blank"
              rel="noopener"
            >
              ▶ 看原片
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
