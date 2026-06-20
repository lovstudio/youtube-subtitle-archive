#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字幕档案 · 项目制续抓 / 持久化工具
==================================================
一个 YouTube 频道 = 一个项目。每个项目独立持久化在 projects/<id>/{store.json, subs/}。
注册表 projects.json 保存项目列表（id/名称/频道/创建时间）。

用法（默认作用于 --project，省略时取唯一项目，多项目时必填）：
  python3 fetch.py projects                         # 列出所有项目
  python3 fetch.py new --channel URL [--name 名 --id slug]   # 新建频道项目
  python3 fetch.py status  --project ID
  python3 fetch.py sync    --project ID [--refresh]
  python3 fetch.py fetch   --project ID [--top N | --all | VIDEO_ID...] [--force]
  python3 fetch.py build                            # 刷新 React 数据快照（全部项目）
  python3 fetch.py export  --project ID             # 导出单文件静态页到 articles/
  python3 fetch.py migrate                          # 把旧的单项目数据迁入 projects/themiror/

通用：--cookies chrome   --proxy http://127.0.0.1:7890   --no-proxy
"""
import os, re, sys, json, glob, time, shutil, argparse, subprocess

HERE     = os.path.dirname(os.path.abspath(__file__))
PROJECTS = os.path.join(HERE, "projects")
REGISTRY = os.path.join(HERE, "projects.json")
TPL      = os.path.join(HERE, "template.html")
WEB_SRC  = os.path.join(HERE, "web", "src")
OUTDIR   = os.path.normpath(os.path.join(HERE, "..", "..", "articles"))
COOKIES  = "chrome"

# ---------------- proxy / yt-dlp ----------------
def setup_proxy(args):
    if getattr(args, "no_proxy", False):
        return
    p = args.proxy or os.environ.get("https_proxy") or "http://127.0.0.1:7890"
    os.environ["https_proxy"] = p
    os.environ["http_proxy"]  = p
    os.environ.setdefault("all_proxy", "socks5://127.0.0.1:7891")

def ytdlp(extra, timeout=120):
    cmd = [sys.executable, "-m", "yt_dlp", "--cookies-from-browser", COOKIES, "--no-warnings"] + extra
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip(), r.stderr
    except Exception as e:
        return "", str(e)

# ---------------- vtt parsing ----------------
TAG = re.compile(r"<[^>]+>")
def ts_to_sec(ts):
    h, m, s = ts.split(":"); return int(h)*3600 + int(m)*60 + float(s)
def sec_to_label(sec):
    sec = int(sec); h=sec//3600; m=(sec%3600)//60; s=sec%60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

def parse_vtt(path):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    out = []
    for b in re.split(r"\n\s*\n", raw):
        lines = [l.rstrip() for l in b.splitlines() if l.strip()]
        tline = next((l for l in lines if "-->" in l), None)
        if not tline:
            continue
        ti = lines.index(tline)
        try:
            sec = ts_to_sec(tline.split("-->")[0].strip().split(" ")[0])
        except Exception:
            continue
        for l in lines[ti+1:]:
            t = re.sub(r"\s+", " ", TAG.sub("", l)).strip()
            if not t or t in [o["text"] for o in out[-3:]]:
                continue
            out.append({"t": round(sec, 2), "ts": sec_to_label(sec), "text": t})
    return out

def clean_title(t):
    return re.sub(r"\s*-\s*.*Video$", "", t or "").strip() or t

def is_trailer(title):
    t = (title or "").strip()
    return "Trailer" in t or t.lower() == "mateusz m"

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-") or "project"

# ---------------- registry / project paths ----------------
def load_registry():
    if os.path.exists(REGISTRY):
        return json.load(open(REGISTRY, encoding="utf-8"))
    return []

def save_registry(reg):
    json.dump(reg, open(REGISTRY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def find_project(reg, pid):
    return next((p for p in reg if p["id"] == pid), None)

def resolve_pid(reg, args):
    pid = getattr(args, "project", None)
    if pid:
        return pid
    if len(reg) == 1:
        return reg[0]["id"]
    raise SystemExit(f"有多个项目，请用 --project 指定其一：{[p['id'] for p in reg]}")

def pdir(pid):     return os.path.join(PROJECTS, pid)
def store_path(pid): return os.path.join(pdir(pid), "store.json")
def subs_dir(pid): return os.path.join(pdir(pid), "subs")

def load_store(pid):
    p = store_path(pid)
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return {"synced_at": "", "discovered": {}, "videos": {}}

def save_store(pid, s):
    os.makedirs(pdir(pid), exist_ok=True)
    json.dump(s, open(store_path(pid), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def sub_path(pid, vid):
    for ext in (".en.vtt", ".en-orig.vtt"):
        p = os.path.join(subs_dir(pid), vid + ext)
        if os.path.exists(p):
            return p
    return None

# ---------------- network ops (project-scoped) ----------------
def channel_url(reg, pid):
    pr = find_project(reg, pid)
    return (pr or {}).get("channel", "")

def discover(reg, pid, s):
    url = channel_url(reg, pid)
    if not url:
        print("  （该项目无频道，跳过发现；用 fetch ID 补片）"); return 0
    if "/videos" not in url and "list=" not in url:
        url = url.rstrip("/") + "/videos"
    out, _ = ytdlp(["--flat-playlist", "--print", "%(id)s|%(title)s", url])
    n = 0
    for line in out.splitlines():
        if "|" in line:
            vid, title = line.split("|", 1)
            if vid not in s["discovered"]:
                n += 1
            s["discovered"][vid] = title
    print(f"  发现 {len(s['discovered'])} 个视频（本次新增 {n}）")
    return n

def fetch_meta(vid, retries=3):
    url = f"https://www.youtube.com/watch?v={vid}"
    for _ in range(retries):
        out, _ = ytdlp(["--print", "%(view_count)s|%(title)s|%(duration)s|%(upload_date)s", url])
        if out and "|" in out:
            p = out.split("|")
            return {"views": int(p[0]) if p[0].isdigit() else 0,
                    "title": p[1], "duration": int(p[2]) if p[2].isdigit() else 0,
                    "upload": p[3]}
        time.sleep(3)
    return None

def fetch_sub(pid, vid, force=False):
    if not force and sub_path(pid, vid):
        return sub_path(pid, vid)
    os.makedirs(subs_dir(pid), exist_ok=True)
    url = f"https://www.youtube.com/watch?v={vid}"
    base = ["--skip-download", "--write-subs", "--write-auto-subs",
            "--sub-langs", "en,en-orig", "--sub-format", "vtt",
            "-o", os.path.join(subs_dir(pid), "%(id)s.%(ext)s"), url]
    ytdlp(base)
    if not sub_path(pid, vid):
        ytdlp(["--extractor-args", "youtube:player_client=android"] + base)
    return sub_path(pid, vid)

def ingest(pid, s, vid, want_meta=True, force=False, verbose=True):
    rec = s["videos"].get(vid, {"id": vid})
    if want_meta and ("views" not in rec or force):
        m = fetch_meta(vid)
        if m:
            rec.update(m)
    rec.setdefault("views", 0)
    rec.setdefault("title", s["discovered"].get(vid, vid))
    rec.setdefault("duration", 0); rec.setdefault("upload", "")
    sp = fetch_sub(pid, vid, force=force)
    if sp:
        lines = parse_vtt(sp)
        rec["lines"] = lines
        rec["wordCount"] = sum(len(l["text"].split()) for l in lines)
        rec["auto"] = sp.endswith("-orig.vtt") or "Kind: captions" in open(sp, encoding="utf-8", errors="ignore").read()[:200]
        rec["has_sub"] = True
        rec["fetched_at"] = time.strftime("%Y-%m-%d")
        if verbose: print(f"  ✓ {clean_title(rec['title']):<26} {len(lines):>3} 行  ({rec['views']:,} 次)")
    else:
        rec["has_sub"] = False
        if verbose: print(f"  ✗ {clean_title(rec['title']):<26} 无字幕可用")
    rec["thumb"] = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
    s["videos"][vid] = rec
    return rec.get("has_sub")

def select_targets(s, mode="top", top=10, ids=None):
    if mode == "ids" and ids:
        return [re.sub(r".*[?&]v=|.*/", "", x).strip() for x in ids if x.strip()]
    pool = [(vid, s["videos"].get(vid, {}).get("views", 0))
            for vid, t in s["discovered"].items() if not is_trailer(t)]
    pool.sort(key=lambda x: x[1], reverse=True)
    ordered = [vid for vid, _ in pool]
    return ordered if mode == "all" else ordered[:top]

# ---------------- data / build ----------------
def compute_data(s):
    vids = [v for v in s["videos"].values() if v.get("has_sub") and v.get("lines")]
    vids.sort(key=lambda r: r.get("views", 0), reverse=True)
    out = []
    for i, r in enumerate(vids):
        out.append({
            "id": r["id"], "rank": i+1,
            "title": clean_title(r["title"]), "fullTitle": r["title"],
            "views": r.get("views", 0), "duration": r.get("duration", 0),
            "upload": r.get("upload", ""), "thumb": r["thumb"],
            "auto": r.get("auto", False),
            "wordCount": r.get("wordCount", 0), "lines": r["lines"],
        })
    return out

def build_snapshot():
    """全部项目 → web/src/snapshot.json，供 React 离线渲染（在线时再走 /api 刷新）。"""
    reg = load_registry()
    projects, data = [], {}
    for pr in reg:
        s = load_store(pr["id"])
        d = compute_data(s)
        data[pr["id"]] = d
        projects.append({"id": pr["id"], "name": pr["name"], "channel": pr.get("channel", ""),
                         "synced_at": s.get("synced_at", ""), "videoCount": len(d)})
    if os.path.isdir(WEB_SRC):
        json.dump({"projects": projects, "data": data},
                  open(os.path.join(WEB_SRC, "snapshot.json"), "w", encoding="utf-8"),
                  ensure_ascii=False)
        print(f"  → 快照 web/src/snapshot.json （{len(projects)} 个项目）")
    return projects

def export_html(pid):
    reg = load_registry(); pr = find_project(reg, pid) or {"name": pid}
    s = load_store(pid); data = compute_data(s)
    tpl = open(TPL, encoding="utf-8").read()
    src_map = {}
    for i, line in enumerate(tpl.splitlines(), 1):
        for m in re.finditer(r"@c:(\w+)", line):
            src_map.setdefault(m.group(1), i)
    html = (tpl.replace("__DATA_JSON__", json.dumps(data, ensure_ascii=False))
               .replace("__SYNCED__", s.get("synced_at") or time.strftime("%Y-%m-%d"))
               .replace("__SRC_MAP__", json.dumps(src_map)).replace("__SRC_FILE__", TPL))
    os.makedirs(OUTDIR, exist_ok=True)
    out = os.path.join(OUTDIR, f"手工川-{pid}-字幕档案.html")
    open(out, "w", encoding="utf-8").write(html)
    print(f"  → 导出 {out} （{pr['name']} · {len(data)} 部）")
    return out

# ---------------- project management ----------------
def create_project(reg, name, channel, pid=None):
    handle = re.sub(r"/.*$", "", re.sub(r".*@", "", channel.split("/videos")[0])) if channel else ""
    pid = pid or slugify(handle or name)
    if find_project(reg, pid):
        raise SystemExit(f"项目 id 已存在：{pid}")
    os.makedirs(subs_dir(pid), exist_ok=True)
    entry = {"id": pid, "name": name or handle or pid, "channel": channel, "created_at": time.strftime("%Y-%m-%d")}
    reg.append(entry); save_registry(reg); save_store(pid, load_store(pid))
    print(f"  + 新建项目 {pid}（{entry['name']}） channel={channel or '无'}")
    return entry

# ---------------- commands ----------------
def cmd_projects(args):
    reg = load_registry()
    if not reg:
        print("（暂无项目，用 new --channel URL 创建，或 migrate 迁移旧数据）"); return
    for p in reg:
        s = load_store(p["id"]); have = sum(1 for v in s["videos"].values() if v.get("has_sub"))
        print(f"  {p['id']:<14} {p['name']:<18} 已抓 {have:>3}  {p.get('channel','')}")

def cmd_new(args):
    reg = load_registry()
    if not args.channel and not args.id:
        raise SystemExit("请提供 --channel URL（或 --id 建空项目）")
    pr = create_project(reg, args.name, args.channel or "", args.id)
    if args.channel:
        s = load_store(pr["id"]); discover(reg, pr["id"], s)
        s["synced_at"] = time.strftime("%Y-%m-%d"); save_store(pr["id"], s)
        print("  提示：再跑 fetch --project %s --top 10 抓字幕" % pr["id"])

def cmd_status(args):
    reg = load_registry(); pid = resolve_pid(reg, args); s = load_store(pid)
    have = [v for v in s["videos"].values() if v.get("has_sub")]
    have.sort(key=lambda r: r.get("views", 0), reverse=True)
    print(f"项目 {pid} · 频道 {channel_url(reg,pid) or '无'} · 上次同步 {s.get('synced_at') or '从未'}")
    print(f"已抓字幕 {len(have)}\n")
    for i, r in enumerate(have):
        print(f"  #{i+1:<2} {r.get('views',0):>11,}  {clean_title(r['title']):<26} {len(r.get('lines',[])):>3}行")

def cmd_sync(args):
    reg = load_registry(); pid = resolve_pid(reg, args); s = load_store(pid)
    print("· 同步频道列表…"); discover(reg, pid, s)
    targets = [vid for vid, t in s["discovered"].items() if not is_trailer(t)]
    miss = [vid for vid in targets if "views" not in s["videos"].get(vid, {}) or args.refresh]
    if miss:
        print(f"· 补元数据 {len(miss)} 个…")
        for vid in miss:
            m = fetch_meta(vid)
            if m:
                rec = s["videos"].setdefault(vid, {"id": vid}); rec.update(m)
                rec["thumb"] = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            time.sleep(1)
    s["synced_at"] = time.strftime("%Y-%m-%d"); save_store(pid, s); build_snapshot()

def cmd_fetch(args):
    reg = load_registry(); pid = resolve_pid(reg, args); s = load_store(pid)
    mode = "ids" if args.ids else ("all" if args.all else "top")
    if (mode in ("top", "all") or not s["discovered"]) and channel_url(reg, pid):
        discover(reg, pid, s); s["synced_at"] = time.strftime("%Y-%m-%d")
    targets = select_targets(s, mode=mode, top=args.top, ids=args.ids)
    if mode == "top" and len(targets) < args.top:
        print(f"· 频道仅 {len(targets)} 部正片（预告片已排除），top {args.top} 已覆盖全部")
    todo = targets if args.force else [v for v in targets if not s["videos"].get(v, {}).get("has_sub")]
    print(f"· 目标 {len(targets)} 个，需抓 {len(todo)} 个（其余已缓存）")
    for vid in todo:
        ingest(pid, s, vid, force=args.force); save_store(pid, s); time.sleep(1.5)
    save_store(pid, s); build_snapshot()

def cmd_build(args):
    build_snapshot()

def cmd_export(args):
    reg = load_registry(); export_html(resolve_pid(reg, args))

def cmd_migrate(args):
    """把旧的单项目数据（HERE 下 store.json/meta.tsv/subs）迁入 projects/themiror/。"""
    reg = load_registry()
    legacy = os.path.join(HERE, "store.json")
    pid = "themiror"
    if not os.path.exists(legacy):
        print("无旧数据可迁。")
    elif find_project(reg, pid):
        print(f"项目 {pid} 已存在，跳过迁移。")
    else:
        os.makedirs(subs_dir(pid), exist_ok=True)
        shutil.move(legacy, store_path(pid))
        for f in (os.path.join(HERE, "meta.tsv"),):
            if os.path.exists(f): shutil.move(f, os.path.join(pdir(pid), "meta.tsv"))
        old_subs = os.path.join(HERE, "subs")
        if os.path.isdir(old_subs):
            for f in glob.glob(os.path.join(old_subs, "*.vtt")):
                shutil.move(f, os.path.join(subs_dir(pid), os.path.basename(f)))
            shutil.rmtree(old_subs, ignore_errors=True)
        reg.append({"id": pid, "name": "Mateusz M", "channel": "https://www.youtube.com/@TheMiro0r/videos",
                    "created_at": time.strftime("%Y-%m-%d")})
        save_registry(reg)
        print(f"  ✓ 迁移完成 → projects/{pid}/")
    build_snapshot()

def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--cookies", default="chrome")
    common.add_argument("--proxy", default=None)
    common.add_argument("--no-proxy", action="store_true")
    common.add_argument("--project", default=None)
    ap = argparse.ArgumentParser(description="字幕档案 · 项目制续抓工具", parents=[common])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("projects", parents=[common])
    p = sub.add_parser("new", parents=[common])
    p.add_argument("--name", default=""); p.add_argument("--channel", default=""); p.add_argument("--id", default=None)
    sub.add_parser("status", parents=[common])
    p = sub.add_parser("sync", parents=[common]); p.add_argument("--refresh", action="store_true")
    p = sub.add_parser("fetch", parents=[common])
    p.add_argument("ids", nargs="*"); p.add_argument("--top", type=int, default=10)
    p.add_argument("--all", action="store_true"); p.add_argument("--force", action="store_true")
    sub.add_parser("build", parents=[common])
    sub.add_parser("export", parents=[common])
    sub.add_parser("migrate", parents=[common])
    args = ap.parse_args()

    global COOKIES; COOKIES = args.cookies
    setup_proxy(args)
    os.makedirs(PROJECTS, exist_ok=True)
    {"projects": cmd_projects, "new": cmd_new, "status": cmd_status, "sync": cmd_sync,
     "fetch": cmd_fetch, "build": cmd_build, "export": cmd_export, "migrate": cmd_migrate}[args.cmd](args)

if __name__ == "__main__":
    main()
