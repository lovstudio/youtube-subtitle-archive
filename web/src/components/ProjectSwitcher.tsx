import { useState } from 'react';
import type { Project } from '../types';

export function ProjectSwitcher({
  projects,
  activeId,
  onSwitch,
  onAdd,
}: {
  projects: Project[];
  activeId: string;
  onSwitch: (id: string) => void;
  onAdd: () => void;
}) {
  const [open, setOpen] = useState(false);
  const active = projects.find((p) => p.id === activeId);
  return (
    <div className="psw">
      <button className="psw-btn" onClick={() => setOpen((o) => !o)} title="切换项目">
        <span className="psw-name">{active?.name ?? '选择项目'}</span>
        <span className="psw-caret">▾</span>
      </button>
      {open && (
        <>
          <div className="psw-scrim" onClick={() => setOpen(false)} />
          <div className="psw-menu">
            <div className="psw-head">YouTube 频道</div>
            {projects.map((p) => (
              <button
                key={p.id}
                className={`psw-item${p.id === activeId ? ' on' : ''}`}
                onClick={() => {
                  onSwitch(p.id);
                  setOpen(false);
                }}
              >
                <span className="psw-item-name">{p.name}</span>
                <span className="psw-item-meta">{p.videoCount ?? p.fetched ?? 0} 部</span>
              </button>
            ))}
            <button
              className="psw-add"
              onClick={() => {
                setOpen(false);
                onAdd();
              }}
            >
              ＋ 新建 YouTube 频道
            </button>
          </div>
        </>
      )}
    </div>
  );
}
