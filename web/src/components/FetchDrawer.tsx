import { useEffect, useRef, useState } from 'react';
import { fetchProjectStatus, streamJob } from '../data';
import type { FetchStatus } from '../types';

export function FetchDrawer({
  pid,
  open,
  onClose,
  onRefreshed,
}: {
  pid: string;
  open: boolean;
  onClose: () => void;
  onRefreshed: () => void;
}) {
  const [status, setStatus] = useState<FetchStatus | null>(null);
  const [log, setLog] = useState('就绪。选一个动作开始续抓，进度会实时显示在这里。');
  const [busy, setBusy] = useState(false);
  const [topN, setTopN] = useState(10);
  const [ids, setIds] = useState('');
  const [force, setForce] = useState(false);
  const [online, setOnline] = useState<boolean | null>(null);
  const logRef = useRef<HTMLPreElement>(null);

  const loadStatus = async () => {
    const s = await fetchProjectStatus(pid);
    setOnline(s !== null);
    setStatus(s);
  };
  useEffect(() => {
    if (open) void loadStatus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, pid]);

  const append = (t: string) =>
    setLog((prev) => {
      const next = prev + t;
      queueMicrotask(() => {
        if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight;
      });
      return next;
    });

  const run = async (path: string, body: unknown) => {
    if (busy) return;
    setBusy(true);
    setLog('▶ 开始…\n');
    try {
      await streamJob(path, body, append);
      append('\n✓ 完成，刷新数据…\n');
      onRefreshed();
      await loadStatus();
    } catch (e) {
      append(`\n✗ 出错：${String(e)}\n（确认已在 web 上层目录运行 python3 serve.py）\n`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className={`scrim${open ? ' open' : ''}`} onClick={onClose} />
      <aside className={`drawer${open ? ' open' : ''}`}>
        <div className="dhead">
          <h4>续抓字幕</h4>
          <button onClick={onClose}>✕</button>
        </div>
        <div className="fstat">
          {online === false ? (
            <span className="warn">后端未连接：在 themiror/ 目录运行 python3 serve.py 后重试</span>
          ) : status ? (
            <>
              已发现 <b>{status.discovered}</b> · 已抓 <b>{status.fetched}</b> · 待抓{' '}
              <b>{status.pending.length}</b> <span className="dim">同步 {status.synced_at || '—'}</span>
            </>
          ) : (
            '…'
          )}
        </div>
        <div className="opt">
          <button disabled={busy} onClick={() => run(`/api/projects/${pid}/sync`, {})}>
            ⟳ 同步频道（发现新片 + 刷新播放量）
          </button>
          <div className="row">
            <button
              disabled={busy}
              onClick={() => run(`/api/projects/${pid}/fetch`, { mode: 'top', top: topN, force })}
            >
              ⬇ 抓前
            </button>
            <input
              id="topN"
              type="number"
              min={1}
              value={topN}
              onChange={(e) => setTopN(Number(e.target.value) || 10)}
            />
            <span>名（按播放量）</span>
          </div>
          <button disabled={busy} onClick={() => run(`/api/projects/${pid}/fetch`, { mode: 'all', force })}>
            ⬇ 抓全部正片
          </button>
          <div className="row">
            <input
              id="idsIn"
              type="text"
              placeholder="视频ID / URL，空格或逗号分隔"
              value={ids}
              onChange={(e) => setIds(e.target.value)}
            />
            <button
              disabled={busy || !ids.trim()}
              onClick={() =>
                run(`/api/projects/${pid}/fetch`, { mode: 'ids', ids: ids.split(/[\s,]+/), force })
              }
            >
              抓指定
            </button>
          </div>
          <label className="chk">
            <input type="checkbox" checked={force} onChange={(e) => setForce(e.target.checked)} />{' '}
            强制重抓（覆盖已有缓存）
          </label>
        </div>
        <div className="flog-wrap">
          <pre className="flog" ref={logRef}>
            {log}
          </pre>
        </div>
        <div className="dfoot">
          抓取走本地 yt-dlp + 浏览器 cookies + 代理；完成后自动刷新并重排名。需先运行 serve.py。
        </div>
      </aside>
    </>
  );
}
