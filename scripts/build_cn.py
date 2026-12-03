#!/usr/bin/env python3
"""构建国内镜像（mismiaow.icu）。

做三件事：
1. 复制站点到 dist/（只复制页面与静态资源，不带仓库文件）
2. 在每个页面 <footer> 里注入备案信息（工信部要求底部展示并链接）
3. 生成指向 mismiaow.icu 的 canonical / sitemap / robots

用法：
    python3 scripts/build_cn.py                # 完整镜像（含服务与报价）
    python3 scripts/build_cn.py --without-offer # 只留技术笔记，不展示付费服务
    python3 scripts/build_cn.py --out /tmp/x
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# —— 备案信息（改这里即可，别在各页面里散着改）——
ICP = "桂ICP备2024047026号-1"
ICP_URL = "https://beian.miit.gov.cn/"
# 如果以后有公安联网备案，填在这里；留空则不显示
POLICE = ""
POLICE_URL = "https://beian.mps.gov.cn/"

DOMAIN = "https://mismiaow.icu"
DEFAULT_OUT = ROOT / "dist"


def beian_block() -> str:
    rows = [f'        <a href="{ICP_URL}" target="_blank" rel="noopener">{html.escape(ICP)}</a>']
    if POLICE:
        rows.append(
            f'        <a href="{POLICE_URL}" target="_blank" rel="noopener">{html.escape(POLICE)}</a>'
        )
    inner = "\n".join(rows)
    return f'      <div class="beian">\n{inner}\n      </div>\n'


def page_url(dist: Path, page: Path) -> str:
    rel = page.relative_to(dist).as_posix()
    if rel.endswith("/index.html"):
        rel = rel[: -len("index.html")]
    elif rel == "index.html":
        rel = ""
    return f"{DOMAIN}/{rel}"


def transform(page: Path, dist: Path, without_offer: bool) -> tuple[bool, bool]:
    text = page.read_text(encoding="utf-8")
    original = text

    if without_offer:
        text = re.sub(
            r"[ \t]*<!-- cn:offer-start -->.*?<!-- cn:offer-end -->\n?",
            "",
            text,
            flags=re.S,
        )
        text = re.sub(r'[ \t]*<a href="#services">[^<]*</a>\n', "", text)

    # 页脚域名换成备案域名，避免国内访客看到 github.io
    text = text.replace("lovesion.github.io", "mismiaow.icu")

    # canonical：让搜索引擎知道国内站是同一份内容的主副本
    if '<link rel="canonical"' not in text:
        canonical = f'<link rel="canonical" href="{page_url(dist, page)}">\n'
        text = text.replace("</head>", canonical + "</head>", 1)

    footed = False
    if "</footer>" in text:
        idx = text.rindex("</footer>")
        text = text[:idx] + beian_block() + text[idx:]
        footed = True

    page.write_text(text, encoding="utf-8")
    return text != original, footed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument(
        "--without-offer",
        action="store_true",
        help="不展示「能接什么」与报价（个人备案更稳妥的形态）",
    )
    args = ap.parse_args()

    out: Path = args.out.resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    shutil.copy2(ROOT / "index.html", out / "index.html")
    shutil.copytree(ROOT / "assets", out / "assets")
    shutil.copytree(ROOT / "notes", out / "notes")
    (out / ".nojekyll").write_text("", encoding="utf-8")

    pages = sorted(out.rglob("*.html"))
    missing_footer = []
    for page in pages:
        changed, footed = transform(page, out, args.without_offer)
        if not footed:
            missing_footer.append(page.relative_to(out).as_posix())
        print(f"  {'改' if changed else '同'}  {page.relative_to(out)}")

    urls = "\n".join(
        f"  <url>\n    <loc>{page_url(out, p)}</loc>\n"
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

    print(f"\n构建完成：{out}")
    print(f"页面数：{len(pages)} ｜ 备案：{ICP} ｜ 形态：{'仅笔记' if args.without_offer else '完整'}")
    if missing_footer:
        print(f"警告：这些页面没有 <footer>，备案信息未注入：{missing_footer}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
