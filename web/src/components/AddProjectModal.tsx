import { useState } from 'react';
import { streamJob } from '../data';

export function AddProjectModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: (newId: string) => void;
}) {
  const [name, setName] = useState('');
  const [channel, setChannel] = useState('');
  const [top, setTop] = useState(10);
  const [log, setLog] = useState('');
  const [busy, setBusy] = useState(false);

  if (!open) return null;

  const submit = async () => {
    if (!channel.trim() || busy) return;
    setBusy(true);
    setLog('▶ 新建项目…\n');
    try {
      const full = await streamJob(
        '/api/projects',
        { name: name.trim() || undefined, channel: channel.trim(), top },
        (t) => setLog((p) => p + t.replace(/\[\[PID:.+?\]\]\n?/, ''))
      );
      const m = full.match(/\[\[PID:(.+?)\]\]/);
      setLog((p) => p + '\n✓ 完成，切换到新项目\n');
      onCreated(m ? m[1] : '');
    } catch (e) {
      setLog((p) => p + `\n✗ 出错：${String(e)}\n（确认已运行 serve.py）\n`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-scrim" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="dhead">
          <h4>新建 YouTube 频道项目</h4>
          <button onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          <label className="fld">
            <span>YouTube 频道 URL / handle</span>
            <input
              type="text"
              placeholder="https://www.youtube.com/@SomeChannel"
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              autoFocus
            />
          </label>
          <label className="fld">
            <span>项目名（留空自动取频道名）</span>
            <input type="text" placeholder="可选" value={name} onChange={(e) => setName(e.target.value)} />
          </label>
          <label className="fld row">
            <span>先抓前</span>
            <input
              type="number"
              min={1}
              value={top}
              onChange={(e) => setTop(Number(e.target.value) || 10)}
            />
            <span>部（按播放量）</span>
          </label>
          <button className="btn solid mk" disabled={busy || !channel.trim()} onClick={submit}>
            {busy ? '抓取中…' : '创建并抓取'}
          </button>
          {log && <pre className="flog">{log}</pre>}
        </div>
      </div>
    </div>
  );
}
