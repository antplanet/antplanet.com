#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布脚本：确保每次推送都把「版本记录/」目录纳入提交。

设计目的（对应约定）：从 v1.6.1 起，每次版本升级都要生成对照文档并登记索引，
且每次推送都必须纳入版本记录目录。本脚本把这条约定变成强制校验，避免遗漏。

用法：
    GH_TOKEN=xxxx python3 tools/publish.py [-m "提交说明"]
    python3 tools/publish.py --check-only        # 只跑预检，不做 git 操作

令牌来源（优先级）：--token 参数 > 环境变量 GH_TOKEN。
令牌不写入任何文件，错误信息中的令牌会被打码。

预检项（任一不通过即中止推送）：
    1. tools/content_data.py 能读取到 version 与 updated；
    2. 版本记录/版本记录索引.md 存在，且登记的最新版本 == 当前站点版本；
    3. 当前版本（非基线）有对应的对照文档 版本变更对照_*_to_v<版本>.html；
    4. 版本记录/ 目录非空。

预检通过后执行：git add 版本记录/ → git add -A → git commit → git push →
刷新跟踪引用 → 核对远端提交与本地 HEAD 一致。
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "tools" / "content_data.py"
RECORDS_DIR = ROOT / "版本记录"
INDEX_FILE = RECORDS_DIR / "版本记录索引.md"
BASELINE = "1.6.0"  # 基线版本，无对照文档
BRANCH = "main"
REMOTE_URL = "https://github.com/antplanet/antplanet.com.git"


def read(path):
    return Path(path).read_text(encoding="utf-8")


def extract_site_version(text):
    """从 content_data.py 的 SITE 字典提取 (version, updated)。纯函数。"""
    ver = re.search(r'"version"\s*:\s*"([^"]+)"', text)
    date = re.search(r'"updated"\s*:\s*"([^"]+)"', text)
    return (ver.group(1) if ver else None, date.group(1) if date else None)


def extract_index_versions(text):
    """从索引表格提取所有登记的版本号（形如 | v1.6.1 |）。纯函数。"""
    return re.findall(r"\|\s*v(\d+\.\d+\.\d+)\s*\|", text)


def check_records(version):
    """返回错误列表；空列表表示预检通过。"""
    errors = []
    if not DATA_FILE.exists():
        return ["缺少 tools/content_data.py"]

    site_version, site_date = extract_site_version(read(DATA_FILE))
    if not site_version or not site_date:
        return ["无法从 content_data.py 读取 version / updated"]

    if not RECORDS_DIR.is_dir():
        return ["缺少 版本记录/ 目录"]
    files = [p.name for p in RECORDS_DIR.iterdir() if p.is_file()]
    if not files:
        errors.append("版本记录/ 目录为空")

    if not INDEX_FILE.exists():
        errors.append("缺少 版本记录/版本记录索引.md")
    else:
        idx_versions = extract_index_versions(read(INDEX_FILE))
        if not idx_versions:
            errors.append("索引中未找到任何版本记录行")
        elif idx_versions[0] != site_version:
            errors.append(
                "索引最新版本 v%s 与站点版本 v%s 不一致（需先登记本次升级）"
                % (idx_versions[0], site_version)
            )

    # 非基线版本必须有对应的对照文档。
    if version != BASELINE:
        pattern = re.compile(r"版本变更对照_.*_to_v" + re.escape(version) + r"\.html$")
        if not any(pattern.match(name) for name in files):
            errors.append(
                "缺少 v%s 的版本变更对照文档（命名应为 版本变更对照_*_to_v%s.html）"
                % (version, version)
            )

    return errors, site_version, site_date


def run_git(args, token=None, check=True):
    """执行 git 命令；返回 (returncode, stdout, stderr)。令牌会被打码。"""
    proc = subprocess.run(
        ["git"] + args, cwd=str(ROOT), capture_output=True, text=True
    )
    err = proc.stderr
    out = proc.stdout
    if token:
        err = err.replace(token, "***")
        out = out.replace(token, "***")
    if check and proc.returncode != 0:
        raise RuntimeError("git %s 失败：%s" % (" ".join(args), err.strip()[:500]))
    return proc.returncode, out, err


def main():
    ap = argparse.ArgumentParser(description="发布脚本：每次推送强制纳入版本记录")
    ap.add_argument("-m", "--message", help="提交说明；缺省为 发布：v<版本>（<日期>）")
    ap.add_argument("--token", help="GitHub 令牌；也可用环境变量 GH_TOKEN")
    ap.add_argument("--check-only", action="store_true", help="只跑预检，不做 git 操作")
    args = ap.parse_args()

    # 先以 content_data.py 的版本做预检（version 参数仅用于对照文档匹配）。
    site_version, site_date = extract_site_version(read(DATA_FILE)) if DATA_FILE.exists() else (None, None)
    result = check_records(site_version or "")
    if isinstance(result, tuple):
        errors, version, date = result
    else:
        errors, version, date = result, site_version, site_date

    if errors:
        print("预检未通过，已中止推送：")
        for e in errors:
            print("  - " + e)
        sys.exit(1)

    print("预检通过：站点版本 v%s（%s），版本记录已登记且对照文档齐备。" % (version, date))
    if args.check_only:
        return

    token = args.token or os.environ.get("GH_TOKEN")
    if not token:
        print("缺少 GitHub 令牌：请通过 --token 或环境变量 GH_TOKEN 提供。")
        sys.exit(1)

    message = args.message or ("发布：v%s（%s）" % (version, date))

    # 强制纳入版本记录目录，再纳入其余改动（排除编译产物 __pycache__）。
    run_git(["add", "-A", "版本记录/"])
    run_git(["add", "-A", "--", ".", ":(exclude)tools/__pycache__/"])

    _, staged, _ = run_git(["diff", "--cached", "--name-only"])
    if staged.strip():
        run_git(["commit", "-m", message])
        print("已提交：%s（%d 个文件）" % (message, len(staged.strip().splitlines())))
    else:
        print("无新增改动，使用现有提交进行推送。")

    auth_url = "https://x-access-token:%s@github.com/antplanet/antplanet.com.git" % token
    try:
        run_git(["push", auth_url, BRANCH], token=token)
        # push 使用显式 URL，不会更新本地跟踪引用，需手动刷新后核对。
        run_git(["fetch", auth_url, "%s:refs/remotes/origin/%s" % (BRANCH, BRANCH)], token=token)
    except RuntimeError as exc:
        print(str(exc))
        sys.exit(1)

    _, local_head, _ = run_git(["rev-parse", "HEAD"])
    _, remote_head, _ = run_git(["rev-parse", "refs/remotes/origin/%s" % BRANCH])
    if local_head.strip() != remote_head.strip():
        print("推送后核对失败：本地 %s 与远端 %s 不一致" % (local_head.strip()[:8], remote_head.strip()[:8]))
        sys.exit(1)

    print("推送完成并核对一致：远端 main = %s" % remote_head.strip()[:8])


if __name__ == "__main__":
    main()
