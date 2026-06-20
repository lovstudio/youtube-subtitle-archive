<h1 align="center">YouTube 字幕档案 · YouTube Subtitle Archive</h1>

<p align="center">
  <strong>把一个 YouTube 频道的字幕抓下来、持久化、可检索。</strong><br>
  <sub>Archive, persist & search a whole YouTube channel's subtitles — project-based · ranked by views · full-text search with timestamp jump</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-CC785C" alt="MIT">
  <img src="https://img.shields.io/badge/backend-Python%20%2B%20yt--dlp-444" alt="Python">
  <img src="https://img.shields.io/badge/frontend-React%20%2B%20Vite-444" alt="React">
</p>

<p align="center">
  <img src="docs/images/demo-main.png" alt="YouTube 字幕档案 主界面" width="100%">
</p>

按频道建项目，自动发现全部正片并按播放量排名；YouTube 滚动式自动字幕被去重成干净的逐行文本，每行带时间戳、一键跳回原片。一个搜索框扫遍整个频道，秒定位某句台词出自哪个视频的第几秒。

---

## 演示 Demo

**跨视频搜索** —— 输入一句台词，左栏实时显示每个视频的命中数，自动跳到首个命中并高亮（图中搜 `breathe`，秒定位到 DESIRE）：

<p align="center">
  <img src="docs/images/demo-search.png" alt="跨视频搜索" width="100%">
</p>

**网页内续抓** —— 「⟳ 续抓」面板：同步频道、抓前 N / 抓全部 / 抓指定视频，进度实时回显，完成自动刷新（走本地 yt-dlp，增量、已抓不重抓）：

<p align="center">
  <img src="docs/images/demo-fetch.png" alt="网页内续抓面板" width="100%">
</p>

## 特性 Features

- **项目制**：一个频道 = 一个项目，各自独立持久化（`projects/<id>/`），互不干扰。
- **自动发现 + 排名**：给一个频道 URL，自动列出全部正片（排除预告片），按真实播放量排序。
- **增量续抓**：已抓字幕缓存复用，只补缺的；支持抓前 N / 抓全部 / 抓指定视频。
- **干净转写**：YouTube 滚动式自动字幕去重成可读逐行文本，每行带时间戳。
- **跨视频搜索**：一个搜索框扫全部视频，左栏实时命中数，自动跳转 + 高亮。
- **一键回原片**：点时间戳直接打开 `youtu.be/<id>?t=<秒>`。
- **两种前端**：React + Vite 开发态（含 [lovinsp](https://github.com/lovstudio/lovinsp) 点元素跳源码）；可按需导出单文件静态 HTML，双击即看、便于分享。

## 快速开始 Quickstart

前置：Python 3.10+、[yt-dlp](https://github.com/yt-dlp/yt-dlp)、Node 18+、pnpm，以及一个**已登录 YouTube 的浏览器**（抓取走浏览器 cookies）。

```bash
# 1) 后端依赖
pip install -r requirements.txt

# 2) 启动后端（多项目 API，默认 :8765）
python3 serve.py --no-open

# 3) 启动前端（默认 :5273，/api 自动代理到 8765）
cd web && pnpm install && pnpm dev
# 打开 http://localhost:5273
```

仓库自带一个演示项目（Mateusz M，`@TheMiro0r`），clone 后即可直接浏览其字幕。新建项目：网页右上项目下拉 →「＋ 新建 YouTube 频道」→ 贴频道 URL。

### CLI

```bash
python3 fetch.py projects                                  # 列出项目
python3 fetch.py new   --channel https://www.youtube.com/@SomeChannel
python3 fetch.py fetch --project some-channel --top 10     # 抓前 10（增量）
python3 fetch.py fetch --project some-channel --all        # 抓全部正片
python3 fetch.py status --project some-channel
python3 fetch.py build                                     # 刷新前端数据快照
python3 fetch.py export --project some-channel             # 导出单文件静态页
```

`--cookies chrome|safari|...`（默认 chrome）、`--proxy http://127.0.0.1:7890` / `--no-proxy` 可按需指定。某些地区直连 YouTube 受限时用 `--proxy`。

## 架构 Architecture

```
fetch.py        # 项目制 CLI：发现/续抓/构建/导出/迁移（仅 stdlib + yt-dlp）
serve.py        # 本地后端：多项目 REST API（列表/新建/删除 + 项目级 data/status/sync/fetch）
template.html   # 单文件静态页模板（export 时渲染）
web/            # React + Vite 前端（项目切换、搜索、续抓抽屉）；dev 下 /api 代理到 serve.py
projects.json   # 项目注册表 [{id,name,channel,created_at}]
projects/<id>/
  store.json    # 规范数据（视频元信息 + 解析后的字幕行）
  subs/         # 原始 .vtt 字幕缓存（抓过不再抓）
```

数据流：抓取写入 `projects/<id>/store.json` → `fetch.py build` 生成 `web/src/snapshot.json`（前端离线渲染）→ 前端运行时再经 `/api` 向 `serve.py` 实时刷新。

## 工作原理（几个关键点）

- **去重**：YouTube 自动字幕是滚动窗口、逐词时间戳的，直接取会大量重复。`parse_vtt` 按「与最近若干行不重复」累积，得到干净逐行文本。
- **排名**：用 `yt-dlp --flat-playlist` 发现频道视频，逐个取 `view_count` 排序；预告片自动排除。
- **不闪的 sticky 头**：滚动时大头图正常滚走，单行标题条是 `height:0` 覆盖层（transform 滑入，零重排），用 IntersectionObserver 触发——避开「可伸缩 sticky + 滚动锚定」的抖动死结。

## 致谢 Credits

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — 字幕与元数据抓取
- [lovinsp](https://github.com/lovstudio/lovinsp) — 开发态点击 DOM 跳源码
- 字体：Anton / Spectral / JetBrains Mono（Google Fonts）

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=lovstudio/youtube-subtitle-archive&type=Date)](https://star-history.com/#lovstudio/youtube-subtitle-archive&Date)

## License

[MIT](./LICENSE) © 2026 [Lovstudio / 手工川工作室](https://lovstudio.ai)
