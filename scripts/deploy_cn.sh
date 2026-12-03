#!/usr/bin/env bash
# 把 dist/ 同步到国内服务器（mismiaow.icu）。
#
# 默认只演练，不改服务器。确认无误再加 --apply。
#
#   CN_HOST=119.29.231.252 CN_USER=ubuntu \
#   CN_PATH=/var/www/site \
#   bash scripts/deploy_cn.sh            # 演练
#   bash scripts/deploy_cn.sh --apply    # 真推
#
# 需要一次性准备：
#   1. 本机生成密钥：ssh-keygen -t ed25519 -f ~/.ssh/<deploy-key> -N ""
#   2. 公钥追加到服务器：ssh-copy-id -i ~/.ssh/<deploy-key>.pub $CN_USER@$CN_HOST
#   3. 服务器上让部署用户能写：sudo chown -R $CN_USER:$CN_USER $CN_PATH

set -euo pipefail

: "${CN_HOST:?请设置 CN_HOST，例如 119.29.231.252}"
: "${CN_USER:?请设置 CN_USER，例如 ubuntu}"
CN_PORT="${CN_PORT:-22}"
CN_PATH="${CN_PATH:-/var/www/site}"
CN_KEY="${CN_KEY:-$HOME/.ssh/<deploy-key>}"

MODE="${1:-dry-run}"
if [[ "$MODE" != "--apply" && "$MODE" != "dry-run" ]]; then
  echo "用法：bash scripts/deploy_cn.sh [--apply]" >&2
  exit 2
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[[ -d "$ROOT/dist" ]] || { echo "dist/ 不存在，先跑 python3 scripts/build_cn.py" >&2; exit 1; }
[[ -f "$CN_KEY" ]] || { echo "找不到密钥 $CN_KEY" >&2; exit 1; }

RSYNC=(-az --delete --human-readable --itemize-changes
  --exclude '.well-known/'
  -e "ssh -i $CN_KEY -p $CN_PORT -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10")

if [[ "$MODE" == "dry-run" ]]; then
  echo "== 演练，不会改动服务器 =="
  RSYNC+=(--dry-run)
fi

rsync "${RSYNC[@]}" "$ROOT/dist/" "$CN_USER@$CN_HOST:$CN_PATH/"

if [[ "$MODE" == "dry-run" ]]; then
  echo
  echo "确认无误后：bash scripts/deploy_cn.sh --apply"
else
  echo
  echo "已推送。到 https://mismiaow.icu/ 检查底部备案信息是否可见。"
fi
