#!/usr/bin/env python3
"""扫描 notes/*/index.html，生成首页列表、文章索引、feed.xml 与 sitemap.xml。

每篇文章需要这几个 meta：
    <meta name="date" content="2026-12-03">
    <meta name="tags" content="KWin, Wayland">
    <meta name="description" content="...">

用法：
    python3 scripts/build_index.py
    python3 scripts/build_index.py --check   # 只检查，不写文件
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
SITE = "https://lovesion.github.io"
SITE_TITLE = "lovesion"
SITE_DESC = "Wayland 桌面、虚拟机直通、把安卓塞进窗口，还有一些不太日常的排查。"

LATEST_START = "<!-- LATEST:START -->"
LATEST_END = "<!-- LATEST:END -->"
LIST_START = "<!-- LIST:START -->"
LIST_END = "<!-- LIST:END -->"


def meta(text: str, name: str, default: str = "") -> str:
    m = re.search(rf'<meta name="{re.escape(name)}" content="([^"]*)"', text)
    return html.unescape(m.group(1)).strip() if m else default


def parse(page: Path) -> dict:
    text = page.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", text, re.S)
    title = html.unescape(m.group(1)).strip() if m else page.parent.name
    rel = page.parent.relative_to(ROOT).as_posix()
    return {
        "title": title,
        "desc": meta(text, "description"),
        "date": meta(text, "date", "1970-01-01"),
        "tags": [t.strip() for t in meta(text, "tags").split(",") if t.strip()],
        "url": f"/{rel}/",
        "abs": f"{SITE}/{rel}/",
        "slug": page.parent.name,
    }


def item(post: dict) -> str:
    tags = " · ".join([post["date"]] + post["tags"])
    return (
        "      <li>\n"
        f'        <a href="{post["url"].lstrip("/")}">\n'
        f'          <span class="post-title">{html.escape(post["title"])}</span>\n'
        f'          <span class="post-desc">{html.escape(post["desc"])}</span>\n'
        f'          <span class="post-meta">{html.escape(tags)}</span>\n'
        "        </a>\n"
        "      </li>"
    )


def replace_region(text: str, start: str, end: str, body: str, where: str) -> str:
    if start not in text or end not in text:
        sys.exit(f"{where} 里找不到 {start} / {end} 标记")
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    return f"{head}{start}\n{body}\n      {end}{tail}"


def render_feed(posts: list[dict]) -> str:
    now = format_datetime(datetime.now(timezone.utc))
    items = []
    for p in posts:
        try:
            dt = datetime.strptime(p["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            pub = format_datetime(dt)
        except ValueError:
            pub = now
        items.append(
            "    <item>\n"
            f"      <title>{html.escape(p['title'])}</title>\n"
            f"      <link>{p['abs']}</link>\n"
            f"      <guid isPermaLink=\"true\">{p['abs']}</guid>\n"
            f"      <pubDate>{pub}</pubDate>\n"
            f"      <description>{html.escape(p['desc'])}</description>\n"
            "    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{html.escape(SITE_TITLE)}</title>\n"
        f"    <link>{SITE}/</link>\n"
        f"    <description>{html.escape(SITE_DESC)}</description>\n"
        "    <language>zh-CN</language>\n"
        f"    <lastBuildDate>{now}</lastBuildDate>\n"
        f'    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>\n'
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def render_sitemap(posts: list[dict]) -> str:
    urls = [f"{SITE}/", f"{SITE}/notes/"] + [p["abs"] for p in posts]
    body = "\n".join(
        f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{posts[0]['date']}</lastmod>\n  </url>"
        for u in urls
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n</urlset>\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查，不写文件")
    args = ap.parse_args()

    pages = sorted(NOTES.glob("*/index.html"))
    if not pages:
        sys.exit("notes/ 下没有文章")

    posts = [parse(p) for p in pages]
    posts.sort(key=lambda p: p["date"], reverse=True)

    for p in posts:
        if p["date"] == "1970-01-01":
            print(f"警告：{p['slug']} 没有 <meta name=\"date\">", file=sys.stderr)

    index = ROOT / "index.html"
    idx_text = index.read_text(encoding="utf-8")
    newest = "\n".join(item(p) for p in posts[:5])
    new_idx = replace_region(idx_text, LATEST_START, LATEST_END, newest, "index.html")

    notes_index = NOTES / "index.html"
    ni_text = notes_index.read_text(encoding="utf-8")
    all_items = "\n".join(item(p) for p in posts)
    new_ni = replace_region(ni_text, LIST_START, LIST_END, all_items, "notes/index.html")

    feed = render_feed(posts)
    sitemap = render_sitemap(posts)

    if args.check:
        changes = []
        if new_idx != idx_text:
            changes.append("index.html")
        if new_ni != ni_text:
            changes.append("notes/index.html")
        if (ROOT / "feed.xml").read_text(encoding="utf-8") != feed if (ROOT / "feed.xml").exists() else True:
            changes.append("feed.xml")
        print("需要更新：" + (", ".join(changes) if changes else "无"))
        return 0 if not changes else 1

    index.write_text(new_idx, encoding="utf-8")
    notes_index.write_text(new_ni, encoding="utf-8")
    (ROOT / "feed.xml").write_text(feed, encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    print(f"已更新：{len(posts)} 篇文章 → 首页 / 索引 / feed.xml / sitemap.xml")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
