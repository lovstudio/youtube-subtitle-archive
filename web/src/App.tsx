import { useEffect, useMemo, useRef, useState } from 'react';
import { AddProjectModal } from './components/AddProjectModal';
import { CompactBar } from './components/CompactBar';
import { FetchDrawer } from './components/FetchDrawer';
import { Hero } from './components/Hero';
import { Rail } from './components/Rail';
import { TopBar } from './components/TopBar';
import { Transcript } from './components/Transcript';
import {
  fetchProjectData,
  fetchProjects,
  fetchProjectStatus,
  initialData,
  initialProjects,
} from './data';
import type { Project, Video } from './types';
import { fmtViews } from './util';

const matchCount = (v: Video, ql: string) =>
  ql ? v.lines.filter((l) => l.text.toLowerCase().includes(ql)).length : 0;

export function App() {
  const [projects, setProjects] = useState<Project[]>(initialProjects);
  const [activeId, setActiveId] = useState<string>(initialProjects[0]?.id ?? '');
  const [dataByPid, setDataByPid] = useState<Record<string, Video[]>>(initialData);

  const [cur, setCur] = useState(0);
  const [query, setQuery] = useState('');
  const [hitIdx, setHitIdx] = useState(0);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [addOpen, setAddOpen] = useState(false);
  const [compact, setCompact] = useState(false);
  const [synced, setSynced] = useState('—');

  const mainRef = useRef<HTMLElement>(null);
  const sentinelRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const curRef = useRef(cur);
  curRef.current = cur;

  const data = dataByPid[activeId] ?? [];
  const current = data[cur];
  const ql = query.toLowerCase();

  // Live refresh project list from the backend (if running).
  useEffect(() => {
    void (async () => {
      const ps = await fetchProjects();
      if (ps?.length) {
        setProjects(ps);
        if (!ps.some((p) => p.id === activeId)) setActiveId(ps[0].id);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Load (or refresh) the active project's data + synced date.
  const loadProject = async (pid: string) => {
    const d = await fetchProjectData(pid);
    if (d) setDataByPid((m) => ({ ...m, [pid]: d }));
    const s = await fetchProjectStatus(pid);
    if (s) setSynced(s.synced_at || '—');
  };
  useEffect(() => {
    setCur(0);
    mainRef.current?.scrollTo({ top: 0 });
    void loadProject(activeId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeId]);

  const totals = useMemo(() => {
    const v = data.reduce((a, r) => a + r.views, 0);
    const l = data.reduce((a, r) => a + r.lines.length, 0);
    return `${fmtViews(v)} 总播放 · ${l} 行`;
  }, [data]);

  const hits = useMemo(
    () =>
      ql && current
        ? current.lines.map((l, i) => (l.text.toLowerCase().includes(ql) ? i : -1)).filter((i) => i >= 0)
        : [],
    [current, ql]
  );

  useEffect(() => setHitIdx(0), [query, cur, activeId]);

  // Auto-jump to the first video that has a match when the current has none.
  useEffect(() => {
    if (!ql || !data.length) return;
    if (matchCount(data[curRef.current], ql) > 0) return;
    const i = data.findIndex((v) => matchCount(v, ql) > 0);
    if (i >= 0) setCur(i);
  }, [ql, data]);

  useEffect(() => {
    if (!hits.length) return;
    document.getElementById(`ln-${hits[hitIdx]}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [hitIdx, hits]);

  // Show the one-line CompactBar once the hero scrolls away (zero-reflow overlay
  // + IntersectionObserver → no flicker).
  useEffect(() => {
    const root = mainRef.current;
    const sentinel = sentinelRef.current;
    if (!root || !sentinel) return;
    const io = new IntersectionObserver(([e]) => setCompact(!e.isIntersecting), {
      root,
      rootMargin: '-56px 0px 0px 0px',
      threshold: 0,
    });
    io.observe(sentinel);
    return () => io.disconnect();
  }, [current]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === '/' && document.activeElement !== searchRef.current) {
        e.preventDefault();
        searchRef.current?.focus();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, []);

  const nav = (d: number) => {
    if (!hits.length) return;
    setHitIdx((i) => (i + d + hits.length) % hits.length);
  };

  const selectVideo = (i: number) => {
    setCur(i);
    mainRef.current?.scrollTo({ top: 0 });
  };

  const copyTranscript = () => {
    if (!current) return;
    navigator.clipboard.writeText(current.lines.map((l) => `[${l.ts}] ${l.text}`).join('\n'));
  };

  const refreshActive = async () => {
    const keepId = current?.id;
    const d = await fetchProjectData(activeId);
    if (d) {
      setDataByPid((m) => ({ ...m, [activeId]: d }));
      const i = d.findIndex((v) => v.id === keepId);
      setCur(i >= 0 ? i : 0);
    }
    const ps = await fetchProjects();
    if (ps?.length) setProjects(ps);
    const s = await fetchProjectStatus(activeId);
    if (s) setSynced(s.synced_at || '—');
  };

  const onProjectCreated = async (newId: string) => {
    const ps = await fetchProjects();
    if (ps?.length) setProjects(ps);
    if (newId) {
      setActiveId(newId); // triggers loadProject via effect
    }
    setAddOpen(false);
  };

  return (
    <div className="stage">
      <TopBar
        projects={projects}
        activeId={activeId}
        onSwitch={setActiveId}
        onAdd={() => setAddOpen(true)}
        totalsLabel={totals}
        synced={synced}
        query={query}
        setQuery={setQuery}
        hit={query ? (hits.length ? { idx: hitIdx, total: hits.length } : null) : null}
        onNav={nav}
        onOpenDrawer={() => setDrawerOpen(true)}
        inputRef={searchRef}
      />
      <Rail
        data={data}
        cur={cur}
        query={query}
        onSelect={selectVideo}
        matchCount={(v) => matchCount(v, ql)}
      />
      <main className="main" ref={mainRef}>
        {current ? (
          <>
            <CompactBar video={current} show={compact} onCopy={copyTranscript} />
            <Hero video={current} onCopy={copyTranscript} />
            <div ref={sentinelRef} aria-hidden style={{ height: 0 }} />
            <Transcript video={current} query={query} currentLine={hits.length ? hits[hitIdx] : -1} />
          </>
        ) : (
          <div className="empty">
            <div className="big">空项目</div>
            <div>点右上「⟳ 续抓」抓取字幕，或在项目下拉里新建 YouTube 频道。</div>
          </div>
        )}
      </main>
      <FetchDrawer
        pid={activeId}
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        onRefreshed={refreshActive}
      />
      <AddProjectModal open={addOpen} onClose={() => setAddOpen(false)} onCreated={onProjectCreated} />
    </div>
  );
}
