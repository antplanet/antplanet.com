# -*- coding: utf-8 -*-
"""昆虫蚂蚁 代码与功能回测脚本。

用法： python3 tools/check.py
输出： 终端逐项 PASS/FAIL + tools/check-report.txt 报告 + tools/check-results.json
覆盖：零第三方资源、内部链接与稳定锚点、数据完整性、CSV/JSON 一致性、
      校验和、JS/Python/SVG 语法、JSON-LD、SEO 元数据、隐私安全、功能要素。
"""
import os
import re
import sys
import json
import csv
import hashlib
import subprocess
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append({"name": name, "ok": bool(ok), "detail": str(detail)})
    print(("  PASS  " if ok else "  FAIL  ") + name + (("  → " + str(detail)) if detail else ""))
    return bool(ok)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


def files(ext, skip=("tools", "版本记录")):
    out = []
    for dp, dn, fn in os.walk(ROOT):
        if any(s in dp.split(os.sep) for s in skip):
            continue
        for f in fn:
            if f.endswith(ext):
                out.append(os.path.relpath(os.path.join(dp, f), ROOT))
    return sorted(out)


print("=" * 72)
print("昆虫蚂蚁 代码与功能回测")
print("=" * 72)

# ---------------------------------------------------------------- 1 文件完整性
print("\n[1] 产物完整性")
manifest = json.loads(read("tools/build-manifest.json"))
PAGES = manifest["pages"]
htmls = files(".html")
check("HTML 页面数量与清单一致", len(htmls) == len(PAGES) + 1, "%d 个（含 404）" % len(htmls))
check("全部清单页面存在", all(exists(p + ".html") for p in PAGES))
for rel in ["index.html", "404.html", "sitemap.xml", "robots.txt", "site.webmanifest",
            "CITATION.cff", "SHA256SUMS.txt", "sw.js",
            "assets/css/site.css", "assets/js/site.js", "assets/js/data.js",
            "data/antplanet.com-dataset.json"]:
    check("存在 " + rel, exists(rel))
svgs = files(".svg")
check("原创 SVG 插图齐全", len(svgs) == len(manifest["svg"]), "%d 张" % len(svgs))
csvs = [f for f in files(".csv")]
check("CSV 数据集齐全", len(csvs) == len(manifest["csv"]), "%d 个" % len(csvs))

# ---------------------------------------------------------------- 2 零第三方资源
print("\n[2] 零第三方资源 / 零网络请求")
# 说明：schema.org / sitemaps.org / w3.org 仅作为结构化数据的命名空间标识符出现，
# 不会被浏览器加载为资源；antplanet.com 为站点自有域名。
ALLOWED_HOSTS = {"antplanet.com", "schema.org", "www.sitemaps.org", "sitemaps.org", "www.w3.org"}
resource_re = re.compile(
    r'(?:<script[^>]+src=|<link[^>]+href=|<img[^>]+src=|<iframe[^>]+src=|<source[^>]+src=|<video[^>]+src=|<audio[^>]+src=|@import\s|url\()\s*["\']?([^"\'>\s)]+)',
    re.I)
bad_resources = []
for f in htmls + files(".css") + files(".svg") + ["./site.webmanifest"]:
    if not exists(f):
        continue
    txt = read(f)
    for m in resource_re.finditer(txt):
        v = m.group(1)
        if v.startswith(("http://", "https://", "//")):
            host = re.sub(r"^https?://", "", v).split("/")[0].split("?")[0]
            if host not in ALLOWED_HOSTS:
                bad_resources.append((f, v))
check("资源加载属性中无第三方地址", not bad_resources, str(bad_resources[:5]) if bad_resources else "0 处")

# 全站绝对 URL 域名白名单
all_urls = set()
for f in htmls + files(".css") + files(".js") + files(".svg") + files(".json") + files(".xml") + ["robots.txt", "CITATION.cff", "site.webmanifest", "SHA256SUMS.txt"]:
    if not exists(f):
        continue
    for u in re.findall(r"https?://[^\s\"'<>\)\},]+", read(f)):
        all_urls.add(re.sub(r"^https?://", "", u.rstrip("/.,;")).split("/")[0])
unknown = sorted(h for h in all_urls if h not in ALLOWED_HOSTS)
check("全站绝对 URL 域名均在白名单内", not unknown,
      "出现域名：" + ", ".join(sorted(all_urls)) if not unknown else "未知：" + str(unknown))

js_all = read("assets/js/site.js") + read("assets/js/data.js") + read("sw.js")
network_calls = re.findall(r"\b(?:fetch\s*\(|XMLHttpRequest|sendBeacon|new\s+Image\s*\(|importScripts\s*\(|navigator\.sendBeacon)", js_all)
# sw.js 内部同源 fetch 属离线缓存逻辑，单独放行；站点脚本不得有对外调用
site_js = read("assets/js/site.js")
check("站点脚本无任何网络调用 API", not re.search(r"\b(?:fetch\s*\(|XMLHttpRequest|sendBeacon|new\s+Image\s*\()", site_js))
check("无外部字体 / CDN / 统计脚本关键字",
      not re.search(r"@font-face|fonts\.googleapis|google-analytics|gtag\(|baidu|hm\.js|umami|plausible|matomo|cdn\.|unpkg|jsdelivr", js_all + read("assets/css/site.css") + "".join(read(h) for h in htmls), re.I))
csp_pages = sorted(set([p + ".html" for p in PAGES] + ["index.html"]))
csp_ok = all("connect-src 'none'" in read(h) and "Content-Security-Policy" in read(h) for h in csp_pages)
check("所有页面 CSP 禁止对外连接", csp_ok, "%d 页" % len(csp_pages))
check("所有页面 CSP 禁止表单提交与插件", all("form-action 'none'" in read(h) and "object-src 'none'" in read(h) for h in csp_pages))

# ---------------------------------------------------------------- 3 链接与锚点
print("\n[3] 内部链接与稳定锚点")
ids_by_page = {}
for h in [p + ".html" for p in PAGES] + ["404.html"]:
    ids_by_page[h] = set(re.findall(r'\bid="([^"]+)"', read(h)))

href_re = re.compile(r'(?:href|src)="([^"]+)"', re.I)
broken, bad_anchor, total_links = [], [], 0
for h in [p + ".html" for p in PAGES] + ["404.html"]:
    txt = read(h)
    for v in href_re.findall(txt):
        if v.startswith(("http://", "https://", "//", "mailto:", "data:", "#")):
            continue
        total_links += 1
        path, _, anc = v.partition("#")
        if path and not exists(path):
            broken.append((h, v))
        if anc:
            target = path if path else h
            if target in ids_by_page and anc not in ids_by_page[target]:
                bad_anchor.append((h, v))
check("所有本地资源链接目标存在", not broken, "检查 %d 条链接" % total_links if not broken else str(broken[:8]))
check("所有锚点引用均命中目标 id", not bad_anchor, "" if not bad_anchor else str(bad_anchor[:8]))

# data-ref / data-copy-link 的锚点
ref_anchors = []
for h in [p + ".html" for p in PAGES]:
    txt = read(h)
    for v in re.findall(r'data-copy-link="([^"]+)"', txt) + \
             [x.split("|", 1)[1] for x in re.findall(r'data-ref="([^"]+)"', txt) if "|" in x]:
        path, _, anc = v.partition("#")
        if anc:
            target = path if path else h
            if target not in ids_by_page or anc not in ids_by_page[target]:
                ref_anchors.append((h, v))
check("复制/引用按钮的锚点全部有效", not ref_anchors, "" if not ref_anchors else str(ref_anchors[:8]))

# 清单锚点 vs 实际
declared = manifest["anchors"]
missing_declared = []
for p, ids in declared.items():
    f = p + ".html"
    for a in ids:
        if a not in ids_by_page.get(f, set()):
            missing_declared.append((p, a))
check("构建清单声明的锚点全部落在页面中", not missing_declared,
      "%d 个锚点" % sum(len(v) for v in declared.values()) if not missing_declared else str(missing_declared[:8]))

# ---------------------------------------------------------------- 4 数据完整性
print("\n[4] 数据完整性与一致性")
ds = json.loads(read("data/antplanet.com-dataset.json"))
meta = ds["meta"]
check("数据集 meta.counts 与实际一致",
      all(meta["counts"][k] == len(ds[k]) for k in ["species", "glossary", "faq", "timeline", "anatomy", "behaviors", "subfamilies", "eco_links", "nest_types"]),
      str(meta["counts"]))
check("数据集含字段字典与许可", len(ds["data_dictionary"]) >= 10 and "license_data" in meta)

dup, empty = [], []
for key, items, required in [
    ("species", ds["species"], ["id", "cn", "latin", "look", "habit", "nest", "tip"]),
    ("glossary", ds["glossary"], ["id", "term", "en", "def", "cat"]),
    ("faq", ds["faq"], ["id", "q", "a", "cat"]),
    ("timeline", ds["timeline"], ["era", "title", "text"]),
    ("anatomy", ds["anatomy"], ["id", "part", "feat", "fn"]),
    ("behaviors", ds["behaviors"], ["id", "title", "text"]),
    ("nest_types", ds["nest_types"], ["id", "title", "text"]),
    ("eco_links", ds["eco_links"], ["id", "title", "text"]),
]:
    seen = set()
    for idx, it in enumerate(items):
        iid = it.get("id", key + "-%02d" % idx)
        if iid in seen:
            dup.append(key + ":" + iid)
        seen.add(iid)
        for r in required:
            if not str(it.get(r, "")).strip():
                empty.append(key + ":" + iid + ":" + r)
check("所有条目 id 在类别内唯一", not dup, str(dup[:5]))
check("所有必填字段非空", not empty, str(empty[:5]))

gid = {g["id"] for g in ds["glossary"]}
sid = {s["id"] for s in ds["species"]}
bad_see = [(g["id"], s) for g in ds["glossary"] for s in g["see"] if s not in gid and s not in sid]
check("术语表 see 相关条目全部存在（术语或图鉴）", not bad_see, "" if not bad_see else str(bad_see[:8]))

# CSV 行/列
csv_bad = []
for fn, key, cols in [
    ("species.csv", "species", 12), ("glossary.csv", "glossary", 6),
    ("faq.csv", "faq", 5), ("timeline.csv", "timeline", 5),
    ("anatomy.csv", "anatomy", 6), ("behaviors.csv", "behaviors", 5),
    ("subfamilies.csv", "subfamilies", 6), ("eco_links.csv", "eco_links", 4),
    ("nest_types.csv", "nest_types", 4), ("observe_fields.csv", "observe_fields", 4)]:
    with open(os.path.join(ROOT, "data", fn), encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if len(rows) - 1 != len(ds[key]) or len(rows[0]) != cols:
        csv_bad.append((fn, len(rows) - 1, len(ds[key]), len(rows[0])))
check("CSV 行数与列数与数据集一致", not csv_bad, "" if not csv_bad else str(csv_bad))

# data.js 一致性
m = re.search(r"window\.AP = (.+);\s*$", read("assets/js/data.js"), re.S)
ap = json.loads(m.group(1)) if m else {}
check("data.js 可解析且站点版本一致", ap.get("site", {}).get("version") == meta["version"])
check("data.js 搜索索引规模合理", len(ap.get("search", [])) >= 300, "%d 条" % len(ap.get("search", [])))
check("搜索索引 URL 全部指向本站页面或锚点",
      all(re.match(r"^[a-z]+\.html(#[a-z0-9-]+)?$", x["url"]) for x in ap.get("search", []) if "url" in x))

# ---------------------------------------------------------------- 5 语法
print("\n[5] 语法与格式")
node_ok, node_err = True, []
try:
    for f in ["assets/js/site.js", "assets/js/data.js", "sw.js"]:
        r = subprocess.run(["node", "--check", os.path.join(ROOT, f)], capture_output=True, text=True)
        if r.returncode != 0:
            node_ok = False
            node_err.append((f, r.stderr.strip()[:200]))
except FileNotFoundError:
    node_ok = False
    node_err.append(("node", "未安装"))
check("JavaScript 语法检查（node --check）", node_ok, str(node_err[:3]))

py_ok = True
for f in ["tools/build.py", "tools/check.py", "tools/content_data.py", "tools/content_pages_a.py", "tools/content_pages_b.py", "tools/art.py"]:
    r = subprocess.run([sys.executable, "-m", "py_compile", os.path.join(ROOT, f)], capture_output=True)
    if r.returncode != 0:
        py_ok = False
check("Python 源文件编译通过", py_ok)

svg_bad = []
for s in svgs:
    try:
        ET.fromstring(read(s))
    except Exception as e:
        svg_bad.append((s, str(e)[:80]))
check("全部 SVG 为合法 XML", not svg_bad, "%d 张" % len(svgs) if not svg_bad else str(svg_bad[:3]))

json_bad = []
for f in files(".json") + ["site.webmanifest"]:
    try:
        json.loads(read(f))
    except Exception as e:
        json_bad.append((f, str(e)[:80]))
check("全部 JSON 可解析（含 webmanifest）", not json_bad, "" if not json_bad else str(json_bad[:3]))

xml_bad = []
for f in files(".xml"):
    try:
        ET.fromstring(read(f))
    except Exception as e:
        xml_bad.append((f, str(e)[:80]))
check("sitemap.xml 为合法 XML", not xml_bad)

# JSON-LD
ld_bad = []
for h in [p + ".html" for p in PAGES]:
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', read(h), re.S):
        try:
            json.loads(block.replace("<\\/", "</"))
        except Exception as e:
            ld_bad.append((h, str(e)[:80]))
check("全部页面 JSON-LD 可解析", not ld_bad, "" if not ld_bad else str(ld_bad[:3]))

# ---------------------------------------------------------------- 6 SEO / 元数据
print("\n[6] SEO 与引用元数据")
seo_bad = []
for h in [p + ".html" for p in PAGES]:
    t = read(h)
    for pat in [r'<title>', r'<meta name="description"', r'<meta name="keywords"',
                r'<link rel="canonical"', r'property="og:title"', r'<html lang="zh-CN"',
                r'<main', r'<footer', r'<h1']:
        if not re.search(pat, t):
            seo_bad.append((h, pat))
check("每页具备 title/description/keywords/canonical/OG/语义结构", not seo_bad, "" if not seo_bad else str(seo_bad[:5]))
sm = read("sitemap.xml")
check("sitemap 页面集合与清单一致", set(re.findall(r"<loc>[^<]+/([a-z]+\.html)</loc>", sm)) ==
      {p + ".html" for p in PAGES if p != "index"} and "antplanet.com/</loc>" in sm)
check("robots.txt 声明 sitemap", "Sitemap:" in read("robots.txt") and "sitemap.xml" in read("robots.txt"))
cff = read("CITATION.cff")
check("CITATION.cff 含版本/许可/推荐引用", all(k in cff for k in ["cff-version", "version:", "license:", "preferred-citation"]))
check("全部页面带 data-page / data-title", all('data-page="' in read(p + ".html") and 'data-title="' in read(p + ".html") for p in PAGES))

# ---------------------------------------------------------------- 7 隐私与安全
print("\n[7] 隐私与内容安全")
priv_bad = [k for k in ["document.cookie", "localStorage", "sessionStorage", "eval(", "sendBeacon"] if k in site_js]
check("站点脚本不含 Cookie/本地持久化/追踪/eval", not priv_bad, str(priv_bad))
check("无表单与账号体系", not re.search(r"<form\b", "".join(read(p + ".html") for p in PAGES)))
check("安全类群条目含远观/就医/专业部门提示",
      "就医" in read("faq.html") and "远观" in read("species.html") and "专业部门" in read("species.html"))
# 站点有「不提供…」的否定声明，因此不能简单匹配这些词；改查是否出现具体药剂/剂量/交易引导
alltext_pages = "".join(read(p + ".html") for p in PAGES)
unsafe_terms = re.findall(r"敌敌畏|吡虫啉|氟虫腈|硼酸|灭蚁灵|氯氰菊酯|饵剂配比|剂量|立即购买|下单|售价|包邮|购买链接", alltext_pages)
check("不提供具体药剂/剂量/活体交易信息", not unsafe_terms and "不提供" in read("about.html"),
      str(unsafe_terms[:5]) if unsafe_terms else "仅含「不提供」声明")

# ---------------------------------------------------------------- 8 校验和
print("\n[8] 校验和")
sha_bad = []
for line in read("SHA256SUMS.txt").splitlines():
    if not line or line.startswith("#"):
        continue
    parts = line.split()
    if len(parts) != 2:
        continue
    h, p = parts
    if not exists(p):
        sha_bad.append((p, "文件缺失"))
        continue
    real = hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()
    if real != h:
        sha_bad.append((p, "校验和不符"))
check("SHA256SUMS 全部校验通过", not sha_bad, "%d 个文件" % len([l for l in read("SHA256SUMS.txt").splitlines() if l and not l.startswith("#")]) if not sha_bad else str(sha_bad[:5]))

# ---------------------------------------------------------------- 9 内容质量
print("\n[9] 内容质量与功能要素")
alltext = "".join(read(p + ".html") for p in PAGES)
placeholder = re.findall(r"example\.com|TODO|FIXME|lorem ipsum|placeholder\.com|待补充|XXX", alltext, re.I)
check("无占位符与占位域名", not placeholder, str(placeholder[:5]))
zh = len(re.findall(r"[\u4e00-\u9fff]", alltext))
check("全站中文正文字量充足", zh > 30000, "约 %d 个汉字" % zh)
check("每个内容页含稳定锚点引用按钮", all("data-ref=" in read(p + ".html") for p in PAGES if p != "index"), "首页为导航页，无分节内容可引用")
check("搜索/主题/回到顶部控件齐全", all(all(k in read(p + ".html") for k in ['id="search-overlay"', 'id="theme-btn"', 'id="totop"', 'id="toast"']) for p in PAGES))
check("图鉴/术语/FAQ 具备筛选功能要素",
      all('data-filter="' in read(f) and 'data-entry' in read(f) for f in ["species.html", "glossary.html", "faq.html"]))
check("引用生成器具备四种格式", all('value="%s"' % k in read("cite.html") for k in ["bibtex", "apa", "gbt", "plain"]))
check("数据下载链接目标存在", all(exists(v) for v in re.findall(r'href="(data/[^"]+)"\s+download', read("cite.html"))))
check("Service Worker 缓存清单覆盖全部页面", all((p + ".html") in read("sw.js") for p in PAGES))

# 中文段落里孤立的小写英文单词——多为未汉化的残留（excavate / farmers 等）。
# 白名单收录刻意保留的技术词、字段名与个别通用学术词；词首大写者（拉丁学名、
# 术语英文对照 Prose 形式）与长串标识符不会被本正则命中。
LANG_OK = {
    "self", "none", "fetch", "globally", "canonical", "author", "title", "year", "urldate",
    "domatium", "disproportionately", "bivouac", "gaster", "mesosoma", "quorum",
}
latin_residue = []
latin_re = re.compile(r'(?:[\u4e00-\u9fff\u3001-\u303f"\']\s{0,2})\b([a-z]{4,})\b(?:\s{0,2}[\u4e00-\u9fff\u3001-\u303f"\'，。；：）])')
for p in PAGES:
    txt = re.sub(r"<script\b.*?</script>", "", read(p + ".html"), flags=re.S | re.I)
    txt = re.sub(r"<style\b.*?</style>", "", txt, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", "", txt)
    txt = __import__("html").unescape(txt)
    for w in latin_re.findall(txt):
        if w not in LANG_OK:
            latin_residue.append("%s:%s" % (p + ".html", w))
check("中文正文无未汉化的孤立英文残留", not latin_residue,
      "疑似：" + ", ".join(sorted(set(latin_residue))[:8]) if latin_residue else "白名单外 0 处")

# 全站中文引号体例统一：正文只用弯引号“”，不出现直角引号「」或半角直引号。
# 逐页去脚本/样式/标签后取纯文本；半角引号仅允许出现在 HTML 属性（已被剥离）。
quote_bad = []
for p in PAGES:
    txt = re.sub(r"<script\b.*?</script>", "", read(p + ".html"), flags=re.S | re.I)
    txt = re.sub(r"<style\b.*?</style>", "", txt, flags=re.S | re.I)
    txt = re.sub(r'<[^>]+>', "", txt)
    if "「" in txt or "」" in txt or '"' in txt:
        n = txt.count("「") + txt.count("」") + txt.count('"')
        quote_bad.append("%s:%d" % (p + ".html", n))
check("中文引号体例统一（仅用弯引号“”）", not quote_bad,
      "异常：" + ", ".join(quote_bad[:6]) if quote_bad else "直角/半角引号 0 处")

# FAQ 条数文案须与数据源一致：标题、正文汇总、筛选统计不得出现过期数字。
faq_n = len(ds["faq"])
faq_html = read("faq.html")
faq_title_ok = ("常见误解辨析：%d 个" % faq_n) in faq_html
faq_sum_ok = ("比记住%d个结论更有用" % faq_n) in faq_html
check("FAQ 标题/汇总数字与数据源一致", faq_title_ok and faq_sum_ok,
      "数据源 %d 条；标题 %s，汇总 %s" % (faq_n, "OK" if faq_title_ok else "不符", "OK" if faq_sum_ok else "不符"))

# 版本记录约定：索引登记的最新版本须等于站点版本，且当前版本有对照文档。
vr_index = os.path.join(ROOT, "版本记录", "版本记录索引.md")
vr_ok = False
vr_note = "缺少索引"
if exists("版本记录/版本记录索引.md"):
    vr_versions = re.findall(r"\|\s*v(\d+\.\d+\.\d+)\s*\|", read("版本记录/版本记录索引.md"))
    cur_v = meta["version"]
    has_doc = any(
        f.startswith("版本变更对照_") and f.endswith("_to_v%s.html" % cur_v)
        for f in os.listdir(os.path.join(ROOT, "版本记录"))
    )
    vr_ok = bool(vr_versions) and vr_versions[0] == cur_v and (cur_v == "1.6.0" or has_doc)
    vr_note = "索引最新 %s，站点 %s，对照文档 %s" % (
        vr_versions[0] if vr_versions else "无", cur_v, "有" if has_doc else "缺")
check("版本记录已登记当前版本且对照文档齐备", vr_ok, vr_note)

# ---------------------------------------------------------------- 汇总
passed = sum(1 for r in RESULTS if r["ok"])
failed = len(RESULTS) - passed
print("\n" + "=" * 72)
print("回测汇总：%d 项检查，通过 %d，失败 %d" % (len(RESULTS), passed, failed))
print("=" * 72)

report = ["昆虫蚂蚁 代码与功能回测报告", "=" * 60,
          "生成时间：" + __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
          "站点版本：v" + meta["version"], "",
          "总计 %d 项 · 通过 %d · 失败 %d" % (len(RESULTS), passed, failed), ""]
for i, r in enumerate(RESULTS, 1):
    report.append("%02d. [%s] %s%s" % (i, "PASS" if r["ok"] else "FAIL", r["name"],
                                       ("  → " + r["detail"]) if r["detail"] else ""))
report += ["", "说明：", "· 回测为静态扫描 + 语法/数据校验；浏览器运行时功能另由无头浏览器实测。",
           "· 站点不发起任何网络请求，全部检查均在本地文件上完成。", ""]
open(os.path.join(ROOT, "tools", "check-report.txt"), "w", encoding="utf-8").write("\n".join(report))
open(os.path.join(ROOT, "tools", "check-results.json"), "w", encoding="utf-8").write(
    json.dumps({"version": meta["version"], "total": len(RESULTS), "passed": passed,
                "failed": failed, "results": RESULTS}, ensure_ascii=False, indent=2) + "\n")
print("报告：tools/check-report.txt · tools/check-results.json")
sys.exit(0 if failed == 0 else 1)
