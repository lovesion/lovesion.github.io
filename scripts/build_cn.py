#!/usr/bin/env python3
"""构建国内镜像（mismiaow.icu）。

1. 复制站点到 dist/（页面 + 静态资源 + feed）
2. 每个页面 <footer> 注入备案信息（工信部要求底部展示并链接）
3. 生成指向 mismiaow.icu 的 canonical / sitemap / robots，feed 里的域名一并替换

用法：
    python3 scripts/build_cn.py
    python3 scripts/build_cn.py --out /tmp/x
"""

from __future__ import annotations

import argparse
import html
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# —— 备案信息（改这里即可，别在各页面里散着改）——
ICP = "桂ICP备2024047026号-1"
ICP_URL = "https://beian.miit.gov.cn/"
# 以后有公安联网备案就填这里，留空则不显示
POLICE = ""
POLICE_URL = "https://beian.mps.gov.cn/"

GH_DOMAIN = "https://lovesion.github.io"
DOMAIN = "https://mismiaow.icu"
DEFAULT_OUT = ROOT / "dist"


def beian_block() -> str:
    rows = [f'        <a href="{ICP_URL}" target="_blank" rel="noopener">{html.escape(ICP)}</a>']
    if POLICE:
        rows.append(
            f'        <a href="{POLICE_URL}" target="_blank" rel="noopener">{html.escape(POLICE)}</a>'
        )
    return '      <div class="beian">\n' + "\n".join(rows) + "\n      </div>\n"


def page_url(page: Path, dist: Path) -> str:
    rel = page.relative_to(dist).as_posix()
    if rel.endswith("/index.html"):
        rel = rel[: -len("index.html")]
    elif rel == "index.html":
        rel = ""
    return f"{DOMAIN}/{rel}"


def transform(page: Path, dist: Path) -> tuple[bool, bool]:
    text = page.read_text(encoding="utf-8")
    original = text

    if '<link rel="canonical"' not in text:
        text = text.replace(
            "</head>", f'<link rel="canonical" href="{page_url(page, dist)}">\n</head>', 1
        )

    footed = "</footer>" in text
    if footed:
        i = text.rindex("</footer>")
        text = text[:i] + beian_block() + text[i:]

    # 页脚域名换成备案域名
    text = text.replace("lovesion.github.io", "mismiaow.icu")

    page.write_text(text, encoding="utf-8")
    return text != original, footed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    out: Path = args.out.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    shutil.copy2(ROOT / "index.html", out / "index.html")
    for name in ("feed.xml", "favicon.ico"):
        if (ROOT / name).exists():
            shutil.copy2(ROOT / name, out / name)
    shutil.copytree(ROOT / "assets", out / "assets")
    shutil.copytree(ROOT / "notes", out / "notes")
    (out / ".nojekyll").write_text("", encoding="utf-8")

    pages = sorted(out.rglob("*.html"))
    missing = []
    for page in pages:
        _, footed = transform(page, out)
        if not footed:
            missing.append(page.relative_to(out).as_posix())
        print(f"  {page.relative_to(out)}")

    # feed 里也换成备案域名
    feed = out / "feed.xml"
    if feed.exists():
        feed.write_text(
            feed.read_text(encoding="utf-8").replace(GH_DOMAIN, DOMAIN), encoding="utf-8"
        )

    urls = "\n".join(
        f"  <url>\n    <loc>{page_url(p, out)}</loc>\n"
        f"    <lastmod>2026-12-03</lastmod>\n  </url>"
        for p in pages
    )
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n",
        encoding="utf-8",
    )
    (out / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n", encoding="utf-8"
    )

    print(f"\n构建完成：{out} ｜ 页面 {len(pages)} ｜ 备案 {ICP}")
    if missing:
        print(f"警告：这些页面没有 <footer>，备案未注入：{missing}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
