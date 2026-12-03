# lovesion.github.io

匿名服务主页。纯静态，无构建、无 JS、无外链字体。

## 文件

```
index.html          单页
assets/style.css    样式
assets/favicon.svg  图标
.nojekyll           跳过 Jekyll 处理
```

## 发布

这个目录就是站点根目录。推到 `lovesion.github.io` 仓库的 `main` 分支即可：

```bash
cd ~/projects/lovesion-site
git init -b main
git add -A
git commit -m "site: 匿名远程排障主页 v1"
gh repo create lovesion.github.io --public --source=. --push
gh api -X POST repos/lovesion/lovesion.github.io/pages \
  -f 'source[branch]=main' -f 'source[path]=/'
```

几分钟后访问 https://lovesion.github.io/ 。

## 本地预览

```bash
cd ~/projects/lovesion-site
python3 -m http.server 8080
# http://localhost:8080
```

## 待补

- [x] 站点与三篇笔记上线
- [x] Profile README（`lovesion/lovesion`）指向站点
- [x] 报障 issue 表单（`.github/ISSUE_TEMPLATE/bug.yml`）
- [ ] 联系方式：目前只有 GitHub issue。若要加邮箱，用一个专门注册的匿名邮箱，不要用常用邮箱。
- [ ] 价格：跑完 3–5 单后按实际工时校准，第二个月起不再打折。
- [ ] 可选：Cloudflare Pages 做镜像，国内访问 GitHub Pages 有时很慢。

## 国内镜像（mismiaow.icu）

同一份源码，两个落地：

| 目标 | 地址 | 内容 |
|---|---|---|
| GitHub Pages | lovesion.github.io | 完整版（服务 + 报价 + 笔记） |
| 备案域名 | mismiaow.icu | 同步版，每页底部注入 `桂ICP备2024047026号-1` |

### 手动构建与推送

```bash
python3 scripts/build_cn.py                 # 完整镜像 → dist/
python3 scripts/build_cn.py --without-offer # 只留笔记，不展示服务与报价

bash scripts/deploy_cn.sh           # 演练
bash scripts/deploy_cn.sh --apply   # 真推（有密钥走 rsync，没有走 tssh）
```

本机实际情况（2026-12-03 核对）：

| 项 | 值 |
|---|---|
| 主机 | `mismiaow.icu:<port>`，用户 `<user>` |
| nginx root | `<nginx-root>`（配置在 `/etc/nginx/conf.d/index.conf`） |
| 证书 | `/etc/pki/nginx/server.crt`（已覆盖该域名） |
| 传输 | `tssh`（密码由 tssh 托管，无部署密钥） |

### 一次性准备（服务器侧）

`<nginx-root>` 原本属于 root，部署账号没有写权限。执行一次即可（只需一次）：

```bash
sudo chown <user>:<user> <nginx-root>
```

之后每次部署都不再需要 sudo。若想保留 root 所有，改为把文件放进去后 `sudo rsync`。

### 自动部署（GitHub Actions）

> 注意：服务器 SSH 在 **<port>**，且安全组按 IP 限制，GitHub Actions 的出口 IP 不固定，大概率连不上。
> 这条流水线留着当「构建检查」用，实际部署用本地 `deploy_cn.sh`。

`.github/workflows/deploy-cn.yml` 在 push 到 main 时自动构建并 rsync。需要在仓库里配置：

| Secret | 值 |
|---|---|
| `CN_SSH_HOST` | `119.29.231.252` |
| `CN_SSH_USER` | 服务器登录用户 |
| `CN_SSH_PORT` | `22`（默认） |
| `CN_SSH_KEY` | `~/.ssh/<deploy-key>` 的**私钥全文** |
| `CN_WEB_ROOT` | `/var/www/site` |

```bash
gh secret set CN_SSH_HOST -b 119.29.231.252
gh secret set CN_SSH_USER -b <user>
gh secret set CN_WEB_ROOT -b /var/www/site
gh secret set CN_SSH_KEY < ~/.ssh/<deploy-key>
```

没配齐之前，工作流只构建、不部署，不会报红。

### 合规注意

- 备案号必须随页面展示并可点击，脚本已注入每个页面（含子页），不要手工删。
- **域名解析不要指向 GitHub Pages**。CNAME 到 `lovesion.github.io` 会让备案接入失效；两个站各用各的域名。
- 个人备案站不要出现经营性表述。若担心，用 `--without-offer` 构建，国内只留技术笔记。
- 若以后有公安联网备案，在 `scripts/build_cn.py` 的 `POLICE` 里填号，会自动追加。

### 排障

- 本机到 `119.29.231.252:22` 是 filtered（安全组或端口不是 22）。用 `CN_PORT` 指定实际端口：
  `CN_PORT=2222 bash scripts/deploy_cn.sh --apply`
- GitHub Actions 的出口 IP 不固定，安全组若按 IP 白名单放行，Actions 基本连不上；
  这种情况用本地 `deploy_cn.sh`，把工作流当「构建检查」用就行。
- nginx 若配了 `expires`，改完 CSS 记得强刷或加版本号。

## 纪律

- 不放真实姓名、照片、城市、公司。
- 不写「多年经验」这类无法验证的话，只写做过什么、结果如何。
- 价格写「起」，正文写清工时上限，避免无限拉扯。
