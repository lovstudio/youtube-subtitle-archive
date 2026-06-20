import type { Video } from '../types';

/**
 * One-line sticky header shown once the full hero scrolls away. It lives in a
 * height:0 sticky wrapper and is absolutely positioned, so toggling it never
 * reflows the scroll content — that's what kills the collapse/scroll-anchor
 * feedback loop that made a resizing sticky hero flicker.
 */
export function CompactBar({
  video,
  show,
  onCopy,
}: {
  video: Video;
  show: boolean;
  onCopy: () => void;
}) {
  return (
    <div className="cbar-wrap">
      <div className={`cbar${show ? ' show' : ''}`}>
        <span className="cno">NO.{video.rank}</span>
        <span className="ctitle">{video.title}</span>
        <div className="cacts">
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
  );
}
