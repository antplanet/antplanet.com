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
    4. 版本记录/ 目录非空；
    5. 内容更新必升版：若上一版本提交以来站点内容有改动，则 version 必须已递增；
       同时 updated 必须等于系统当天日期（按实际整理日，不虚构未来日期）。

「内容更新必升版」的判定：定位最近一次 version 字段变化的提交（即上一个版本的发布点），
比较该提交之后 HEAD 及工作区中「站点内容文件」的差异；若内容有变而版本号未变大，
即中止并列出改动文件。纯维护动作（回测报告时间戳、编译产物、版本记录文档、README）
不计为站点内容改动。

预检通过后执行：git add 版本记录/ → git add -A → git commit → git push main →
刷新跟踪引用 → 核对远端提交与本地 HEAD 一致 → 同步 gh-pages 发布分支。

【发布分支策略】线上只发布「网页及网页点击/加载可达的资源」。main 为源码仓库
（含 tools/、版本记录/、README、LICENSE、robots.txt），gh-pages 为发布分支，
仅含白名单文件。每次推送后自动用临时 Git 索引从 main 的 HEAD 构造 gh-pages 树并推送，
确保开发物料永久不进入线上，且发布内容与源码始终同步。
"""

import argparse
import datetime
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

# 「站点内容文件」判定：这些路径发生改动即视为内容更新，必须升版。
# 纯维护动作（回测报告、编译产物、版本记录文档、README、发布脚本自身）不计入。
CONTENT_PREFIXES = ("data/", "assets/css/", "assets/js/")
CONTENT_SUFFIXES = (".html",)
CONTENT_EXACT = (
    "CITATION.cff", "SHA256SUMS.txt", "sitemap.xml", "site.webmanifest", "robots.txt",
    "tools/content_data.py", "tools/content_pages_a.py", "tools/content_pages_b.py", "tools/build.py",
)
IGNORE_PATHS = ("tools/check-report.txt", "tools/check-results.json", "tools/runtime-report.txt",
                "tools/build-manifest.json", "tools/__pycache__/", "版本记录/", "README.md",
                "tools/publish.py", "tools/check.py", "tools/runtime_test.py", ".gitignore")

# gh-pages 发布白名单：只有这些文件进入线上（网页及网页点击/加载可达资源）。
# 明确排除：tools/ 与 版本记录/ 整目录，以及 README.md / LICENSE。
# robots.txt 需上线（供搜索引擎读取），故加入 PUBLISH_EXACT。
PUBLISH_DENY_PREFIX = ("tools/", "版本记录/")
PUBLISH_DENY_EXACT = {"README.md", "LICENSE"}
PUBLISH_EXACT = {"CITATION.cff", "SHA256SUMS.txt", "sitemap.xml", "site.webmanifest",
                 "sw.js", "CNAME", ".nojekyll", "robots.txt"}
PUBLISH_PREFIX = ("assets/", "data/")
PUBLISH_SUFFIX = (".html",)


def is_publishable(path):
    """判断文件是否应发布到线上（网页点击/加载可达）。纯函数。

    硬排除 tools/ 与 版本记录/ 优先于 .html 后缀规则，避免对照文档混入线上。
    """
    p = path.strip()
    if p.startswith(PUBLISH_DENY_PREFIX):
        return False
    if p in PUBLISH_DENY_EXACT:
        return False
    if p in PUBLISH_EXACT:
        return True
    if p.startswith(PUBLISH_PREFIX):
        return True
    if p.endswith(PUBLISH_SUFFIX):
        return True
    return False


def version_tuple(text):
    """把 '1.6.2' 解析为可比较的元组 (1,6,2)。"""
    try:
        return tuple(int(x) for x in text.split("."))
    except (ValueError, AttributeError):
        return (0,)


def is_content_path(path):
    """判断单个变更路径是否属于站点内容（需升版）。纯函数。"""
    p = path.strip().lstrip("./")
    if any(p.startswith(ig) for ig in IGNORE_PATHS):
        return False
    if p in CONTENT_EXACT:
        return True
    if p.startswith(CONTENT_PREFIXES):
        return True
    if p.endswith(CONTENT_SUFFIXES):
        return True
    return False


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


def prev_release_point():
    """返回 (commit_sha, prev_version)：最近一次改变 version 字段的已提交版本。

    用 -G 精确匹配 version 行的变化；返回 None 表示仓库历史中找不到（如首次发布）。
    """
    rc, out, _ = run_git(["log", "-G", r'"version"\s*:', "--format=%H", "--", "tools/content_data.py"])
    if rc != 0:
        return None
    commits = [line.strip() for line in out.splitlines() if line.strip()]
    if not commits:
        return None
    sha = commits[0]
    rc, src, _ = run_git(["show", "%s:tools/content_data.py" % sha])
    prev_ver = extract_site_version(src)[0] if rc == 0 else None
    return (sha, prev_ver)


def content_changes_since(sha):
    """返回自 sha 提交以来（含工作区未提交改动）发生变化的站点内容文件路径集合。"""
    if not sha:
        return set()
    _, out, _ = run_git(["diff", "--name-only", sha, "--"])
    paths = set(line.strip() for line in out.splitlines() if line.strip())
    return set(p for p in paths if is_content_path(p))


def check_version_bump(site_version, site_date):
    """内容更新必升版校验。返回错误列表；空列表表示通过。"""
    errors = []
    today = datetime.date.today().isoformat()
    point = prev_release_point()
    if not point or not point[1]:
        return errors  # 无历史基线，跳过
    sha, prev_ver = point
    changed = content_changes_since(sha)
    if not changed:
        return errors  # 无内容改动，无需升版

    if version_tuple(site_version) <= version_tuple(prev_ver):
        errors.append(
            "自上一版本 v%s 以来有 %d 个站点内容文件改动，但 version 仍为 v%s（未递增）：%s"
            % (prev_ver, len(changed), site_version, ", ".join(sorted(changed)[:8]))
        )
    if site_date != today:
        errors.append(
            "整理日期 updated=%s 与当天实际日期 %s 不符，请按实际整理日更新（不虚构未来日期）"
            % (site_date, today)
        )
    return errors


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


def build_publish_tree():
    """用临时索引从 main HEAD 构造 gh-pages 的树（仅白名单文件）。

    返回 (tree_sha, 文件列表, 排除列表)。不改动真实索引或工作区。
    """
    import tempfile
    fd, idx = tempfile.mkstemp(prefix="gh-pages-index-")
    os.close(fd)
    os.unlink(idx)  # 让 git 以空索引开始
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    try:
        run_git(["read-tree", "HEAD"], env=env)
        rc, out, _ = run_git(["ls-files", "-z"], env=env)
        paths = [p.decode("utf-8") for p in out.encode("utf-8").split(b"\0") if p]
        drop = [p for p in paths if not is_publishable(p)]
        for p in drop:
            run_git(["update-index", "--force-remove", "--", p], env=env)
        tree = run_git(["write-tree"], env=env)[1].strip()
        rc, ls, _ = run_git(["ls-tree", "-r", "-z", "--name-only", tree])
        files = [f.decode("utf-8") for f in ls.encode("utf-8").split(b"\0") if f]
        return tree, files, drop
    finally:
        if os.path.exists(idx):
            os.unlink(idx)


def sync_gh_pages(token, message):
    """从 main HEAD 构造白名单树，提交到 gh-pages 分支并推送。"""
    PUBLISH_BRANCH = "gh-pages"
    tree, files, drop = build_publish_tree()

    # 防御：线上不得含 tools/ 或 版本记录/。
    leak = [f for f in files if f.startswith(PUBLISH_DENY_PREFIX)]
    if leak:
        raise RuntimeError("发布树含禁止上线文件，已中止：%s" % ", ".join(leak[:8]))

    # 以树构造提交；若 gh-pages 已存在则以其为父提交，保留历史。
    parent_args = []
    rc, out, _ = run_git(["rev-parse", "--verify", "refs/heads/%s" % PUBLISH_BRANCH], check=False)
    if rc == 0 and out.strip():
        parent_args = ["-p", out.strip()]
    rc, commit, err = run_git(
        ["commit-tree", tree] + parent_args + ["-m", message], check=False
    )
    if rc != 0:
        raise RuntimeError("构造 gh-pages 提交失败：%s" % err.strip()[:300])
    commit = commit.strip()
    run_git(["update-ref", "refs/heads/%s" % PUBLISH_BRANCH, commit])

    auth_url = "https://x-access-token:%s@github.com/antplanet/antplanet.com.git" % token
    run_git(["push", auth_url, "%s:%s" % (PUBLISH_BRANCH, PUBLISH_BRANCH)], token=token)
    run_git(["fetch", auth_url, "%s:refs/remotes/origin/%s" % (PUBLISH_BRANCH, PUBLISH_BRANCH)], token=token)

    _, local, _ = run_git(["rev-parse", "refs/heads/%s" % PUBLISH_BRANCH])
    _, remote, _ = run_git(["rev-parse", "refs/remotes/origin/%s" % PUBLISH_BRANCH])
    if local.strip() != remote.strip():
        raise RuntimeError("gh-pages 推送后核对失败")
    print("gh-pages 已同步：%d 个网页文件，排除 %d 个开发/文档文件，提交 %s" %
          (len(files), len(drop), commit[:8]))
    return files


def run_git(args, token=None, check=True, env=None):
    """执行 git 命令；返回 (returncode, stdout, stderr)。令牌会被打码。"""
    proc = subprocess.run(
        ["git"] + args, cwd=str(ROOT), capture_output=True, text=True, env=env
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

    # 追加「内容更新必升版」校验（依赖 git 历史，单独执行）。
    bump_errors = check_version_bump(version, date)
    if bump_errors:
        errors = errors + bump_errors

    if errors:
        print("预检未通过，已中止推送：")
        for e in errors:
            print("  - " + e)
        sys.exit(1)

    print("预检通过：站点版本 v%s（%s），版本记录已登记、对照文档齐备、升版校验通过。" % (version, date))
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

    # 同步 gh-pages 发布分支（线上只含网页，排除 tools/ 与版本记录）。
    try:
        sync_gh_pages(token, "发布网页：v%s（%s）" % (version, date))
    except RuntimeError as exc:
        print(str(exc))
        sys.exit(1)


if __name__ == "__main__":
    main()
