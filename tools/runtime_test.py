# -*- coding: utf-8 -*-
"""昆虫蚂蚁 浏览器运行时功能回测（可复现）。

用法： python3 tools/runtime_test.py
原理： 用内置 HTTP 服务托管站点，调用无头 Chromium 真实加载并执行
       tools/runtime-test.html（引用站点真实的 data.js / site.js），
       再对若干正式页面做冒烟检查与控制台错误检测。
输出： 终端结果 + tools/runtime-report.txt
"""
import os
import re
import sys
import shutil
import socket
import threading
import subprocess
import functools
import http.server
import socketserver
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = shutil.which("chromium") or shutil.which("google-chrome") or shutil.which("chromium-browser")
FLAGS = ["--headless", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
         "--virtual-time-budget=5000", "--enable-logging=stderr", "--v=0"]


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def copyfile(self, source, outputfile):
        # Chromium 取到 DOM 后可能提前关闭连接，忽略这类传输中断噪音
        try:
            super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError):
            pass


def run_chrome(url, timeout=90):
    r = subprocess.run([CHROME] + FLAGS + ["--dump-dom", url],
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout, r.stderr


def main():
    results = []
    if not CHROME:
        print("FAIL | 未找到 Chromium / Chrome，无法执行浏览器回测")
        sys.exit(1)

    port = free_port()
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    httpd.allow_reuse_address = True
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()
    base = "http://127.0.0.1:%d" % port
    print("=" * 72)
    print("昆虫蚂蚁 浏览器运行时功能回测（无头 Chromium）")
    print("=" * 72)

    try:
        # ---- 1 交互功能测试 ----
        out, err = run_chrome(base + "/tools/runtime-test.html")
        m = re.search(r"RUNTIME-TEST-BEGIN(.*?)RUNTIME-TEST-END", out, re.S)
        if not m:
            results.append(("FAIL", "交互测试页面未产出结果", "检查 Chromium 是否可执行脚本"))
            print("\n".join("%s | %s | %s" % r for r in results))
        else:
            lines = [l.strip() for l in re.sub(r"<[^>]+>", "", m.group(1)).splitlines() if l.strip()]
            for l in lines:
                if l.startswith("PASS") or l.startswith("FAIL"):
                    parts = l.split(" | ", 2)
                    results.append((parts[0], parts[1] if len(parts) > 1 else l,
                                    parts[2] if len(parts) > 2 else ""))
            for st, name, detail in results:
                print("  %-4s  %s%s" % (st, name, ("  → " + detail) if detail else ""))

        # ---- 2 正式页面冒烟测试 ----
        print("\n[正式页面冒烟]")
        smoke = [
            ("index.html", "全站内容地图", "首页内容地图渲染"),
            ("species.html", "日本弓背蚁", "图鉴类群渲染"),
            ("glossary.html", "真社会性", "术语条目渲染"),
            ("faq.html", "白蚁是白色的蚂蚁吗", "辨析条目渲染"),
            ("cite.html", "@misc", "引用生成器被 JS 实际执行"),
            ("taxonomy.html", "Content-Security-Policy", "CSP 安全策略存在"),
            ("anatomy.html", "ant-anatomy.svg", "原创 SVG 插图引用"),
            ("about.html", "无第三方统计", "合规说明渲染"),
        ]
        console_errors = []
        for page, needle, name in smoke:
            try:
                out2, err2 = run_chrome(base + "/" + page)
                ok = needle in out2 and len(out2) > 3000
                results.append(("PASS" if ok else "FAIL", name, page))
                print("  %-4s  %s  → %s" % ("PASS" if ok else "FAIL", name, page))
                for kw in ["Refused to load", "Uncaught", "violates the following Content Security Policy",
                           "net::ERR", "SyntaxError", "ReferenceError"]:
                    if kw in err2:
                        console_errors.append((page, kw))
            except Exception as e:
                results.append(("FAIL", name, str(e)[:100]))
                print("  FAIL  %s  → %s" % (name, str(e)[:100]))
        results.append(("PASS" if not console_errors else "FAIL", "正式页面无 CSP 违规/JS 异常/网络错误",
                        "0 项" if not console_errors else str(console_errors[:5])))
        print("  %-4s  %s  → %s" % ("PASS" if not console_errors else "FAIL",
                                     "正式页面无 CSP 违规/JS 异常/网络错误",
                                     "0 项" if not console_errors else str(console_errors[:5])))
    finally:
        httpd.shutdown()
        httpd.server_close()

    passed = sum(1 for r in results if r[0] == "PASS")
    failed = len(results) - passed
    print("\n" + "=" * 72)
    print("运行时回测汇总：%d 项 · 通过 %d · 失败 %d" % (len(results), passed, failed))
    print("=" * 72)

    rep = ["昆虫蚂蚁 浏览器运行时功能回测报告", "=" * 60,
           "时间：" + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "浏览器：" + (CHROME or "无"), "",
           "总计 %d 项 · 通过 %d · 失败 %d" % (len(results), passed, failed), ""]
    for i, (st, name, detail) in enumerate(results, 1):
        rep.append("%02d. [%s] %s%s" % (i, st, name, ("  → " + detail) if detail else ""))
    rep += ["", "说明：测试由无头 Chromium 真实加载站点并执行站点 JS；",
            "HTTP 服务仅用于本地托管文件，站点本身不发起任何外部网络请求。", ""]
    open(os.path.join(ROOT, "tools", "runtime-report.txt"), "w", encoding="utf-8").write("\n".join(rep))
    print("报告：tools/runtime-report.txt")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
