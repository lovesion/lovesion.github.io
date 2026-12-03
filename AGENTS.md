# 公开仓库约定

这个仓库是 GitHub Pages 的源，推上去的内容和提交历史都会公开。

## 不写原值

- 不在对话、提交说明、文档、代码注释里写出真实的部署参数：主机与端口、SSH 用户名、服务器绝对路径、密钥文件名。
- 需要引用时用占位符：`<host>`、`<port>`、`<user>`、`<path>`、`<deploy-key>`。
- 读取 `deploy.env`、旧的部署文档或历史版本时，先经过过滤器，不要直接 `cat` / `grep` 原值：

  ```bash
  git show HEAD:README.md | python3 scripts/secret_scan.py --filter
  ```

## 提交与推送

- 首次 clone 后装 hook：`git config core.hooksPath .githooks`
- `pre-commit` 查暂存区，`commit-msg` 查提交说明，`pre-push` 查全部历史。
- 推送前手动跑一遍：`python3 scripts/secret_scan.py --all`
- 不要用 `--no-verify` 绕过；命中就改内容，不要改规则。
- 真实部署值只放在本地 `deploy.env`（已被忽略），模板见 `deploy.env.example`。
