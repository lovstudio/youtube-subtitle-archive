import snapshot from './snapshot.json';
import type { FetchStatus, Project, Video } from './types';

const snap = snapshot as unknown as { projects: Project[]; data: Record<string, Video[]> };

/** Bundled snapshot (written by `fetch.py build`) — works offline. */
export const initialProjects: Project[] = snap.projects ?? [];
export const initialData: Record<string, Video[]> = snap.data ?? {};

async function getJSON<T>(url: string): Promise<T | null> {
  try {
    const r = await fetch(url);
    if (!r.ok) return null;
    return (await r.json()) as T;
  } catch {
    return null;
  }
}

export const fetchProjects = () => getJSON<Project[]>('/api/projects');
export const fetchProjectData = (pid: string) => getJSON<Video[]>(`/api/projects/${pid}/data`);
export const fetchProjectStatus = (pid: string) =>
  getJSON<FetchStatus>(`/api/projects/${pid}/status`);

export async function deleteProject(pid: string): Promise<boolean> {
  try {
    const r = await fetch(`/api/projects/${pid}`, { method: 'DELETE' });
    return r.ok;
  } catch {
    return false;
  }
}

/** POST a streaming job; calls onLog for each chunk. Returns full log text. */
export async function streamJob(
  path: string,
  body: unknown,
  onLog: (chunk: string) => void
): Promise<string> {
  const r = await fetch(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body ?? {}),
  });
  if (!r.body) throw new Error('no stream');
  const reader = r.body.getReader();
  const dec = new TextDecoder();
  let full = '';
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    const chunk = dec.decode(value, { stream: true });
    full += chunk;
    onLog(chunk.replace('[[DONE]]', ''));
  }
  return full;
}
