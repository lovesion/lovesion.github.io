#!/usr/bin/env python3
"""公开仓库敏感信息闸门。

三种用法：

    python3 scripts/secret_scan.py --staged     # pre-commit：只查暂存区
    python3 scripts/secret_scan.py --history    # pre-push：查全部提交与提交说明
    python3 scripts/secret_scan.py --all        # 工作区 + 暂存区 + 历史
    python3 scripts/secret_scan.py --filter < in > out   # 把输出里的敏感值遮掉

规则来源：

  - deploy.env（本地、未跟踪）里的 CN_HOST / CN_PORT / CN_USER / CN_PATH / CN_KEY
  - CI 里同名环境变量（CN_HOST / CN_PORT / CN_USER / CN_PATH）
  - 通用的私钥、云厂商 token、密码赋值、内网 IP 模式

命中只报告规则名、文件和行号，不回显原值。任何命中都以非零退出。
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_REPORT = 200
ENV_KEYS = ("CN_HOST", "CN_PORT", "CN_USER", "CN_PATH", "CN_KEY")


def git(*args: str) -> bytes:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace").strip())
    return proc.stdout


def load_env() -> dict[str, str]:
    env = {key: os.environ.get(key, "") for key in ENV_KEYS}
    path = ROOT / "deploy.env"
    if not path.is_file():
        return env
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip("'\"")
    return env


def basename(value: str) -> str:
    if not value:
        return ""
    return value.rstrip("/").split("/")[-1]


def compile_rules(env: dict[str, str]) -> tuple[list[tuple[str, re.Pattern[str]]], list[tuple[str, re.Pattern[str]]]]:
    """返回 (deploy 规则, 通用规则)。"""
    derived: list[tuple[str, re.Pattern[str]]] = []
    generic: list[tuple[str, re.Pattern[str]]] = []

    host = env.get("CN_HOST", "").strip()
    port = env.get("CN_PORT", "").strip()
    user = env.get("CN_USER", "").strip()
    path = env.get("CN_PATH", "").strip()
    key = basename(env.get("CN_KEY", ""))

    def add(target, name, pattern):
        try:
            target.append((name, re.compile(pattern)))
        except re.error:
            pass

    if len(user) >= 3:
        add(derived, "deploy-user", rf"(?<![A-Za-z0-9_.-]){re.escape(user)}(?![A-Za-z0-9_.-])")
    if path.strip("/"):
        add(derived, "deploy-path", re.escape(path.rstrip("/")))
    if key and key not in {"deploy_key", ".ssh", "id_rsa", "id_ed25519"}:
        add(derived, "deploy-key", re.escape(key))
    if host and port:
        add(derived, "deploy-host-port", rf"{re.escape(host)}\s*:\s*{re.escape(port)}")
    if user and host:
        add(derived, "deploy-user-at-host", rf"{re.escape(user)}@{re.escape(host)}")
    if port:
        add(derived, "deploy-port", rf"(?:CN_PORT\s*[:=]\s*|-p\s+){re.escape(port)}(?![0-9])")

    add(generic, "private-key", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")
    add(generic, "github-token", r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")
    add(generic, "aws-key", r"\bAKIA[0-9A-Z]{16}\b")
    add(generic, "slack-token", r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")
    add(generic, "api-key", r"\b(?:sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9_-]{20,})\b")
    add(
        generic,
        "password-assign",
        r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\s*[:=]\s*['\"]?"
        r"(?![<$*]|example|your)\S{12,}",
    )
    return derived, generic


def is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8000]


def scan_text(text: str, rules: list[tuple[str, re.Pattern[str]]]) -> list[tuple[str, int]]:
    hits: list[tuple[str, int]] = []
    seen: set[tuple[str, int]] = set()
    for name, regex in rules:
        for match in regex.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            if (name, line) in seen:
                continue
            seen.add((name, line))
            hits.append((name, line))
            if len(hits) >= MAX_REPORT:
                return hits
    return hits


def rules_for(path: str, derived, generic):
    # 模板文件本来就该写占位符/示例值，只跑通用规则
    if path.endswith("deploy.env.example"):
        return generic
    # 第三方压缩代码里 password 之类的字段太多，跳过密码赋值这一条
    if path.startswith("assets/vendor/"):
        return [(name, regex) for name, regex in generic if name != "password-assign"]
    return derived + generic


def emit(rule: str, scope: str, path: str, line: int) -> None:
    print(f"[secret-gate] 命中 rule={rule} scope={scope} file={path} line={line}")


def scan_blob(scope: str, path: str, data: bytes, derived, generic) -> int:
    if is_binary(data):
        return 0
    hits = scan_text(data.decode("utf-8", "replace"), rules_for(path, derived, generic))
    for rule, line in hits:
        emit(rule, scope, path, line)
    return len(hits)


def iter_worktree():
    for raw in git("ls-files", "-z", "-co", "--exclude-standard").split(b"\0"):
        if not raw:
            continue
        path = raw.decode("utf-8", "surrogateescape")
        file = ROOT / path
        if file.is_file():
            yield path, file.read_bytes()


def iter_staged():
    for raw in git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACM").split(b"\0"):
        if not raw:
            continue
        path = raw.decode("utf-8", "surrogateescape")
        yield path, git("show", f":{path}")


def iter_history():
    for rev in git("rev-list", "--branches", "--tags").decode().split():
        short = rev[:7]
        message = git("log", "-1", "--format=%B", rev)
        yield f"commit-msg:{short}", "commit-msg", message
        for entry in git("ls-tree", "-r", "-z", rev).split(b"\0"):
            if not entry:
                continue
            meta, _, raw_path = entry.partition(b"\t")
            parts = meta.split()
            if len(parts) < 3 or parts[1] != b"blob":
                continue
            path = raw_path.decode("utf-8", "surrogateescape")
            yield f"{short}:{path}", path, git("cat-file", "blob", parts[2].decode())


def run_filter(derived, generic) -> int:
    data = sys.stdin.buffer.read()
    text = data.decode("utf-8", "surrogateescape")
    for name, regex in generic:
        text = regex.sub(f"<redacted:{name}>", text)
    for name, regex in derived:
        text = regex.sub(f"<redacted:{name}>", text)
    port = load_env().get("CN_PORT", "").strip()
    if port:
        text = re.sub(rf"(?<![0-9]){re.escape(port)}(?![0-9])", "<redacted:deploy-port>", text)
    sys.stdout.buffer.write(text.encode("utf-8", "surrogateescape"))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="公开仓库敏感信息闸门")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--staged", action="store_true")
    group.add_argument("--worktree", action="store_true")
    group.add_argument("--history", action="store_true")
    group.add_argument("--all", action="store_true")
    group.add_argument("--filter", action="store_true")
    group.add_argument("--message-file", metavar="FILE")
    args = parser.parse_args()

    env = load_env()
    derived, generic = compile_rules(env)

    if args.filter:
        return run_filter(derived, generic)

    total = 0
    if args.message_file:
        total += scan_blob("commit-msg", args.message_file,
                           Path(args.message_file).read_bytes(), derived, generic)
    if args.staged or args.all:
        for path, data in iter_staged():
            total += scan_blob("staged", path, data, derived, generic)
    if args.worktree or args.all:
        for path, data in iter_worktree():
            total += scan_blob("worktree", path, data, derived, generic)
    if args.history or args.all:
        seen: set[tuple[str, str]] = set()
        for scope, path, data in iter_history():
            if is_binary(data):
                continue
            text = data.decode("utf-8", "replace")
            for rule, line in scan_text(text, rules_for(path, derived, generic)):
                key = (rule, path)
                if key in seen:
                    continue
                seen.add(key)
                emit(rule, scope, path, line)
                total += 1
                if total >= MAX_REPORT:
                    break

    if total:
        print(f"[secret-gate] 共 {total} 处命中，已阻止。修掉后重试；不要用 --no-verify。")
        return 1
    print("[secret-gate] 干净")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as exc:
        print(f"[secret-gate] 扫描失败：{exc}", file=sys.stderr)
        sys.exit(2)
