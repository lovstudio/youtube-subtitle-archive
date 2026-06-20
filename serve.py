#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字幕档案 · 项目制后端。让 React 网页直接管理多个频道项目（列表/新建/删除/续抓）。
  python3 serve.py [--port 8765] [--no-open] [--cookies chrome] [--proxy URL | --no-proxy]
"""
import os, json, time, argparse, threading, webbrowser, contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import fetch as F

LOCK = threading.Lock()

class Streamer:
    def __init__(self, wfile): self.w = wfile
    def write(self, s):
        if s:
            try: self.w.write(s.encode("utf-8")); self.w.flush()
            except Exception: pass
    def flush(self): pass

def project_status(pid):
    s = F.load_store(pid)
    have = [v for v in s["videos"].values() if v.get("has_sub")]
    discovered = sum(1 for vid, t in s["discovered"].items() if not F.is_trailer(t))
    pending = [{"id": vid, "title": F.clean_title(t)}
               for vid, t in s["discovered"].items()
               if not F.is_trailer(t) and not s["videos"].get(vid, {}).get("has_sub")]
    return {"synced_at": s.get("synced_at", ""), "discovered": discovered,
            "fetched": len(have), "pending": pending}

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def log_message(self, *a): pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _stream_head(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()

    def _body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if not n: return {}
        try: return json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception: return {}

    def _parts(self):
        return self.path.split("?")[0].strip("/").split("/")

    # ---------- GET ----------
    def do_GET(self):
        p = self._parts()
        if p == [""] or p == ["index.html"]:
            self._send(200, "字幕档案后端运行中。请用 React 应用（Vite dev / 构建产物）访问，它会代理 /api。",
                       "text/plain; charset=utf-8")
        elif p == ["api", "projects"]:
            reg = F.load_registry()
            out = [{"id": pr["id"], "name": pr["name"], "channel": pr.get("channel", ""),
                    **project_status(pr["id"])} for pr in reg]
            self._send(200, json.dumps(out, ensure_ascii=False))
        elif len(p) == 4 and p[0] == "api" and p[1] == "projects" and p[3] == "data":
            self._send(200, json.dumps(F.compute_data(F.load_store(p[2])), ensure_ascii=False))
        elif len(p) == 4 and p[0] == "api" and p[1] == "projects" and p[3] == "status":
            self._send(200, json.dumps(project_status(p[2]), ensure_ascii=False))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    # ---------- POST ----------
    def do_POST(self):
        p = self._parts()
        if p == ["api", "projects"]:
            return self._create(self._body())
        if len(p) == 4 and p[0] == "api" and p[1] == "projects" and p[3] == "sync":
            return self._sync(p[2])
        if len(p) == 4 and p[0] == "api" and p[1] == "projects" and p[3] == "fetch":
            return self._fetch(p[2], self._body())
        self._send(404, json.dumps({"error": "not found"}))

    # ---------- DELETE ----------
    def do_DELETE(self):
        p = self._parts()
        if len(p) == 3 and p[0] == "api" and p[1] == "projects":
            import shutil
            with LOCK:
                reg = [x for x in F.load_registry() if x["id"] != p[2]]
                F.save_registry(reg)
                shutil.rmtree(F.pdir(p[2]), ignore_errors=True)
                F.build_snapshot()
            return self._send(200, json.dumps({"ok": True}))
        self._send(404, json.dumps({"error": "not found"}))

    # ---------- streaming jobs ----------
    def _create(self, body):
        name = body.get("name", ""); channel = body.get("channel", ""); top = int(body.get("top", 10) or 10)
        self._stream_head()
        with LOCK, contextlib.redirect_stdout(Streamer(self.wfile)):
            try:
                reg = F.load_registry()
                pr = F.create_project(reg, name, channel)
                print(f"[[PID:{pr['id']}]]")
                s = F.load_store(pr["id"])
                if channel:
                    print("· 同步频道列表…"); F.discover(reg, pr["id"], s)
                    s["synced_at"] = time.strftime("%Y-%m-%d"); F.save_store(pr["id"], s)
                    targets = F.select_targets(s, "top", top)
                    print(f"· 抓前 {len(targets)} 部…")
                    for v in targets:
                        if not s["videos"].get(v, {}).get("has_sub"):
                            F.ingest(pr["id"], s, v); F.save_store(pr["id"], s); time.sleep(1.5)
                F.save_store(pr["id"], s); F.build_snapshot()
            except SystemExit as e:
                print(f"✗ {e}")
            print("[[DONE]]")

    def _sync(self, pid):
        self._stream_head()
        with LOCK, contextlib.redirect_stdout(Streamer(self.wfile)):
            reg = F.load_registry(); s = F.load_store(pid)
            print("· 同步频道列表…"); F.discover(reg, pid, s)
            targets = [v for v, t in s["discovered"].items() if not F.is_trailer(t)]
            miss = [v for v in targets if "views" not in s["videos"].get(v, {})]
            if miss:
                print(f"· 补播放量 {len(miss)} 个…")
                for v in miss:
                    m = F.fetch_meta(v)
                    if m:
                        r = s["videos"].setdefault(v, {"id": v}); r.update(m)
                        r["thumb"] = f"https://i.ytimg.com/vi/{v}/hqdefault.jpg"
                    time.sleep(1)
            s["synced_at"] = time.strftime("%Y-%m-%d"); F.save_store(pid, s); F.build_snapshot()
            print("[[DONE]]")

    def _fetch(self, pid, body):
        mode = body.get("mode", "top"); top = int(body.get("top", 10) or 10)
        ids = body.get("ids") or []; force = bool(body.get("force", False))
        self._stream_head()
        with LOCK, contextlib.redirect_stdout(Streamer(self.wfile)):
            reg = F.load_registry(); s = F.load_store(pid)
            if (mode in ("top", "all") or not s["discovered"]) and F.channel_url(reg, pid):
                print("· 同步频道列表…"); F.discover(reg, pid, s); s["synced_at"] = time.strftime("%Y-%m-%d")
            targets = F.select_targets(s, mode=mode, top=top, ids=ids)
            if mode == "top" and len(targets) < top:
                print(f"· 频道仅 {len(targets)} 部正片（预告片已排除），top {top} 已覆盖全部")
            todo = targets if force else [v for v in targets if not s["videos"].get(v, {}).get("has_sub")]
            print(f"· 目标 {len(targets)} 个，需抓 {len(todo)} 个（其余已缓存）")
            for v in todo:
                F.ingest(pid, s, v, force=force); F.save_store(pid, s); time.sleep(1.5)
            F.save_store(pid, s); F.build_snapshot()
            print("[[DONE]]")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--cookies", default="chrome")
    ap.add_argument("--proxy", default=None)
    ap.add_argument("--no-proxy", action="store_true")
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    F.COOKIES = a.cookies
    F.setup_proxy(a)
    os.makedirs(F.PROJECTS, exist_ok=True)
    url = f"http://localhost:{a.port}/"
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    print(f"字幕档案后端（项目制）已启动 → {url}")
    print("React 应用的 /api 代理到这里。Ctrl-C 退出。")
    if not a.no_open:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\n已退出。")

if __name__ == "__main__":
    main()
