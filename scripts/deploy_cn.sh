#!/usr/bin/env bash
# 把 dist/ 同步到国内服务器（主机/用户/端口/路径从 deploy.env 读取）。
#
#   bash scripts/deploy_cn.sh            # 演练，不碰服务器
#   bash scripts/deploy_cn.sh --apply    # 真推
#
# 两种传输方式：
#   1) 有部署密钥（CN_KEY）→ rsync
#   2) 没有密钥但装了 tssh → tar over ssh（密码由 tssh 托管）
#   强制某一种：DEPLOY_VIA=rsync|tssh
#
# 首次部署前，服务器上要一次性放权（否则目标目录是 root 的）：
#   sudo chown <user>:<user> <path>

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${DEPLOY_ENV:-$ROOT/deploy.env}"
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  . "$ENV_FILE"
fi

: "${CN_HOST:?请设置 CN_HOST（参考 deploy.env.example）}"
: "${CN_USER:?请设置 CN_USER（参考 deploy.env.example）}"
: "${CN_PORT:?请设置 CN_PORT（参考 deploy.env.example）}"
: "${CN_PATH:?请设置 CN_PATH（参考 deploy.env.example）}"
CN_KEY="${CN_KEY:-$HOME/.ssh/deploy_key}"
DEPLOY_VIA="${DEPLOY_VIA:-auto}"

MODE="${1:-dry-run}"
if [[ "$MODE" != "--apply" && "$MODE" != "dry-run" ]]; then
  echo "用法：bash scripts/deploy_cn.sh [--apply]" >&2
  exit 2
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ ! -d "$ROOT/dist" ]]; then
  echo "dist/ 不存在，先跑 python3 scripts/build_cn.py" >&2
  exit 1
fi

use_tssh=0
case "$DEPLOY_VIA" in
  tssh) use_tssh=1 ;;
  rsync) use_tssh=0 ;;
  auto) [[ -f "$CN_KEY" ]] || use_tssh=1 ;;
  *) echo "DEPLOY_VIA 只能是 auto / rsync / tssh" >&2; exit 2 ;;
esac

if ((use_tssh)); then
  command -v tssh >/dev/null || { echo "没有密钥，也没装 tssh" >&2; exit 1; }
  if [[ "$MODE" == "dry-run" ]]; then
    echo "== 演练（tssh）：先把 dist/ 打包，再解到 $CN_HOST:$CN_PATH =="
    tar -tzf <(tar -czf - -C "$ROOT/dist" .) | head -20
    echo "..."
    echo "确认后：bash scripts/deploy_cn.sh --apply"
    exit 0
  fi
  tar -czf - -C "$ROOT/dist" . \
    | tssh "$CN_HOST" -- "mkdir -p '$CN_PATH' && tar -xzf - -C '$CN_PATH'"
  echo "已推送。检查 https://mismiaow.icu/ 底部备案信息。"
  exit 0
fi

: "${CN_USER:?rsync 模式需要 CN_USER}" "${CN_PORT:?}"
[[ -f "$CN_KEY" ]] || { echo "找不到密钥 $CN_KEY" >&2; exit 1; }

RSYNC=(-az --human-readable --itemize-changes
  --exclude '.well-known/'
  --exclude 'aur/'
  -e "ssh -i $CN_KEY -p $CN_PORT -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10")

if [[ "$MODE" == "dry-run" ]]; then
  echo "== 演练（rsync），不会改动服务器 =="
  RSYNC+=(--dry-run)
else
  RSYNC+=(--delete)
fi

rsync "${RSYNC[@]}" "$ROOT/dist/" "$CN_USER@$CN_HOST:$CN_PATH/"

if [[ "$MODE" == "dry-run" ]]; then
  echo
  echo "确认无误后：bash scripts/deploy_cn.sh --apply"
else
  echo
  echo "已推送。检查 https://mismiaow.icu/ 底部备案信息。"
fi
