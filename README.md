[简体中文](README.md) · [English](README.en.md)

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

## 公开仓库自检

仓库和提交历史都是公开的。首次 clone 后装 hook：

```bash
git config core.hooksPath .githooks
```

推送前从头到尾扫一遍（工作区 + 暂存区 + 全部历史 + 提交说明）：

```bash
python3 scripts/secret_scan.py --all
```

规则来自本地 `deploy.env` 和通用密钥模式；命中只报规则与位置，不回显原值。

## 国内镜像（mismiaow.icu）

主机、SSH 端口、用户、nginx root 和部署密钥都从本地 `deploy.env` 读取，该文件不进仓库（模板见 `deploy.env.example`）：

```bash
cp deploy.env.example deploy.env   # 填真实值
python3 scripts/build_cn.py        # → dist/，每页注入备案号
bash scripts/deploy_cn.sh          # 演练
bash scripts/deploy_cn.sh --apply
```

| 项 | 变量 |
|---|---|
| 主机 | `CN_HOST` |
| SSH 端口 / 用户 | `CN_PORT` / `CN_USER` |
| nginx root | `CN_PATH` |
| 部署密钥 | `CN_KEY`（rsync），没密钥时退化为 tssh + tar |

备案：`桂ICP备2024047026号-1`，常量在 `scripts/build_cn.py` 顶部。每个页面（含子页）自动注入到页脚，不需要手工维护。

## 评论

自建 [Artalk](https://artalk.js.org/) v2.10.1，跑在 `mismiaow.icu` 那台机器上，SQLite 存储。

| 项 | 值 |
|---|---|
| 服务 | `~/artalk/artalk`，监听 `127.0.0.1:23366` |
| 配置 | `~/artalk/artalk.yml` |
| 数据 | `~/artalk/data/artalk.db` |
| 管理员 | `lovesion`，密码见 `~/artalk/ADMIN.txt`（改完密码记得删） |
| 对外路径 | `/comments/`（nginx 反代） |
| 前端 | `assets/vendor/Artalk.{iife.js,css}`，自托管，不走 CDN |
| 守护 | crontab `@reboot` + 每 5 分钟探活 |

**审核策略：全人工，先审后发。** `moderator.pending_default: true`，新评论一律进待审队列，管理员在后台点通过才展示。没有接入任何 AI 或自动放行。

配置里有四个坑，改配置时别踩：

| 配置 | 值 | 为什么 |
|---|---|---|
| `login_timeout` | `604800` | **不写默认 0**，签发的 token 一秒就过期，表现为「登录成功但所有管理接口 403」 |
| `auth.enabled` | `false` | 开了会加载鉴权插件，评论框变成「登录」按钮，读者没法匿名发言 |
| `auth.anonymous` | `true` | 允许匿名（填昵称邮箱）；仍然先审后发 |
| `captcha.action_limit` | `3` | 同一 IP 连续 3 次操作后要求图片验证码 |

管理员只存数据库（bcrypt），配置文件里**不写** `admin_users` 明文密码。创建/重置：

```bash
cd ~/artalk
./artalk admin -w ~/artalk -c ./artalk.yml \
  --name lovesion --email lovesion@users.noreply.github.com --password '新密码'
```

**改完密码必须重启**，并且删掉 `ADMIN.txt`。

常用操作：

```bash
# 后台（登录后审核评论）
https://mismiaow.icu/comments/

# 重启
pkill -x artalk; cd ~/artalk && setsid -f ./artalk server -w ~/artalk -c ./artalk.yml >> data/stdout.log 2>&1

# 看日志
tail -f ~/artalk/data/artalk.log

# 直接查待审
sqlite3 ~/artalk/data/artalk.db "select id,nick,content from comments where is_pending=1;"
```

nginx 反代两条，由 `~/artalk/apply-nginx.sh` 与 `~/artalk/apply-nginx-api.sh` 一次性写入（带备份与失败回滚）：

- `/comments/` → `127.0.0.1:23366/`（后台页面与控件 API）
- `/api/v2/` → `127.0.0.1:23366/api/v2/`（后台前端写死了绝对路径，必须单独转发）

国内读者访问 giscus 会很慢，所以没用它；Artalk 走自己的域名，国内直连。

## 纪律

- 不放真实姓名、照片、城市、公司。
- 只写自己真跑过、能复现的东西；没验证的写「未验证」。
- 不做经营性表述（个人备案的要求）。
