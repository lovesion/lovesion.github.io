# lovesion.github.io

个人博客。纯静态：无构建框架、无 JS 依赖（评论用 giscus 懒加载）、无外链字体。

## 结构

```
index.html              首页（文章列表由脚本生成）
notes/                  文章，一篇一个目录
  index.html            文章索引（列表由脚本生成）
  <slug>/index.html     正文
assets/style.css        样式
feed.xml                RSS（脚本生成）
sitemap.xml             sitemap（脚本生成）
scripts/build_index.py  扫描文章 → 首页列表 / 索引 / feed / sitemap
scripts/build_cn.py     生成国内镜像（注入备案）
scripts/deploy_cn.sh    部署到 mismiaow.icu
```

## 写一篇新文章

1. 建目录 `notes/<slug>/`，从任意一篇复制 `<head>` 骨架。
2. 至少要有这几个 meta：

```html
<meta name="description" content="一句话摘要">
<meta name="date" content="2026-12-04">
<meta name="tags" content="Wayland, KWin">
```

3. 正文用 `<h2>` 分节，代码用 `<pre><code>`，清单用 `<ul class="checklist">`。
4. 结尾放评论区块（从别的文章复制 `<section class="comments">`）。
5. 跑一次：

```bash
python3 scripts/build_index.py
```

首页列表、文章索引、`feed.xml`、`sitemap.xml` 会一起更新。

## 发布

```bash
git add -A && git commit -m "post: <标题>" && git push
```

GitHub Pages 自动部署（约 1 分钟）。

## 国内镜像（mismiaow.icu）

```bash
python3 scripts/build_cn.py      # → dist/，每页注入备案号
bash scripts/deploy_cn.sh        # 演练
bash scripts/deploy_cn.sh --apply
```

| 项 | 值 |
|---|---|
| 主机 | `mismiaow.icu:<port>`，用户 `<user>` |
| nginx root | `<nginx-root>` |
| 传输 | 部署密钥 `~/.ssh/<deploy-key>`（rsync），没密钥时退化为 tssh + tar |

备案：`桂ICP备2024047026号-1`，常量在 `scripts/build_cn.py` 顶部。每个页面（含子页）自动注入到页脚，不需要手工维护。

## 评论

用 giscus（基于 GitHub Discussions），配置写在各文章页的 `<script>` 里：

- repo: `lovesion/lovesion.github.io`
- category: `General`

**需要一次性在仓库上安装 [giscus App](https://github.com/apps/giscus)**，否则评论框会提示未安装。装完不用改任何代码。

国内读者访问 giscus.app 可能偏慢；如果以后评论区活跃起来，可以换成自建 Waline（服务端在这台机器上，需要一次 nginx 配置）。

## 纪律

- 不放真实姓名、照片、城市、公司。
- 只写自己真跑过、能复现的东西；没验证的写「未验证」。
- 不做经营性表述（个人备案的要求）。
