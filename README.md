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

## 纪律

- 不放真实姓名、照片、城市、公司。
- 不写「多年经验」这类无法验证的话，只写做过什么、结果如何。
- 价格写「起」，正文写清工时上限，避免无限拉扯。
