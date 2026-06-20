import type { Project } from '../types';
import { ProjectSwitcher } from './ProjectSwitcher';

export function TopBar({
  projects,
  activeId,
  onSwitch,
  onAdd,
  totalsLabel,
  synced,
  query,
  setQuery,
  hit,
  onNav,
  onOpenDrawer,
  inputRef,
}: {
  projects: Project[];
  activeId: string;
  onSwitch: (id: string) => void;
  onAdd: () => void;
  totalsLabel: string;
  synced: string;
  query: string;
  setQuery: (q: string) => void;
  hit: { idx: number; total: number } | null;
  onNav: (d: number) => void;
  onOpenDrawer: () => void;
  inputRef: React.RefObject<HTMLInputElement>;
}) {
  return (
    <header className="topbar">
      <div className="brand">
        <b>YouTube 字幕档案</b>
        <small>YOUTUBE SUBTITLE ARCHIVE</small>
      </div>
      <ProjectSwitcher projects={projects} activeId={activeId} onSwitch={onSwitch} onAdd={onAdd} />
      <div className="search">
        <span className="ic">⌕</span>
        <input
          ref={inputRef}
          type="text"
          placeholder="跨视频搜索台词…  (回车跳下一处 · Esc 清空)"
          autoComplete="off"
          spellCheck={false}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              onNav(e.shiftKey ? -1 : 1);
            }
            if (e.key === 'Escape') setQuery('');
          }}
        />
        <div className="res">
          {query &&
            (hit ? (
              <>
                <button onClick={() => onNav(-1)}>↑</button>
                <span>
                  {hit.idx + 1}/{hit.total}
                </span>
                <button onClick={() => onNav(1)}>↓</button>
              </>
            ) : (
              <span style={{ color: 'var(--faint)' }}>本片 0 处</span>
            ))}
        </div>
      </div>
      <button className="fbtn" onClick={onOpenDrawer}>
        ⟳ 续抓
      </button>
      <div className="topmeta">
        手工川工作室 · LOVSTUDIO
        <br />
        <b>{totalsLabel}</b>
        <br />
        <span style={{ color: 'var(--faint)', fontSize: 9, letterSpacing: '.2em' }}>
          同步 {synced}
        </span>
      </div>
    </header>
  );
}
