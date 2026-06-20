import type { Video } from '../types';
import { highlightParts, isMusic } from '../util';

export function Transcript({
  video,
  query,
  currentLine,
}: {
  video: Video;
  query: string;
  /** Index of the line that is the active search hit (for .cur styling). */
  currentLine: number;
}) {
  const ql = query.toLowerCase();
  return (
    <div className="script" id="script">
      {video.lines.map((l, li) => {
        const music = isMusic(l.text);
        const hit = !!query && l.text.toLowerCase().includes(ql);
        return (
          <div
            key={li}
            id={`ln-${li}`}
            className={`ln${music ? ' music' : ''}${hit ? ' hit' : ''}${
              li === currentLine ? ' cur' : ''
            }`}
          >
            <div
              className="tc"
              title={`跳到 ${l.ts}`}
              onClick={() =>
                window.open(`https://youtu.be/${video.id}?t=${Math.floor(l.t)}`, '_blank')
              }
            >
              {l.ts}
            </div>
            <div className="tx">
              {hit
                ? highlightParts(l.text, query).map((p, k) =>
                    p.hit ? <mark key={k}>{p.s}</mark> : <span key={k}>{p.s}</span>
                  )
                : l.text}
            </div>
          </div>
        );
      })}
    </div>
  );
}
