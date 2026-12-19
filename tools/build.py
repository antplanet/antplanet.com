# -*- coding: utf-8 -*-
"""昆虫蚂蚁 站点构建脚本（唯一真相源 → 全部静态产物）。

用法： python3 tools/build.py
输出： 站点根目录（本脚本上两级）下的 HTML、SVG、数据文件、站点元数据。
设计约束：产物不引用任何第三方资源，不发起任何网络请求，file:// 可直接运行。
"""
import os
import re
import csv
import json
import html
import base64
import hashlib
import datetime

import content_data as CD
import content_pages_a as PA
import content_pages_b as PB
import art

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
IMG = os.path.join(ASSETS, "img")
JS = os.path.join(ASSETS, "js")
DATA = os.path.join(ROOT, "data")
os.makedirs(IMG, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

SITE = CD.SITE
DOMAIN = SITE["domain"]
VERSION = SITE["version"]
UPDATED = SITE["updated"]
PAGES = {}
PAGES.update(PA.PAGES_A)
PAGES.update(PB.PAGES_B)

# 术语“相关条目”可指向术语表或图鉴，统一解析为正确链接与中文标签
GLOSSARY_IDS = {g["id"] for g in CD.GLOSSARY}
SPECIES_IDS = {s["id"] for s in CD.SPECIES}
ID_LABEL = {}
for _g in CD.GLOSSARY:
    ID_LABEL[_g["id"]] = _g["term"]
for _s in CD.SPECIES:
    ID_LABEL[_s["id"]] = _s["cn"]

ORDER = [it[0] for g in CD.NAV for it in g["items"]]
ANCHORS = {}   # page -> set(ids)
SECTION_INDEX = []  # (page, id, title, text)
DATASET_FILES = []
SHA_ROWS = []

def csp_for(inline_script=""):
    """生成 CSP：内联脚本以 sha256 哈希白名单放行，不使用 unsafe-inline。

    inline_script 为页面内 <script>（当前仅 JSON-LD 数据块）的原始文本；
    站点所有内联 style 已抽为 CSS 类，故 style-src 无需 unsafe-inline。
    """
    script_src = "script-src 'self'"
    if inline_script:
        digest = base64.b64encode(hashlib.sha256(inline_script.encode("utf-8")).digest()).decode("ascii")
        script_src += " 'sha256-%s'" % digest
    return ("default-src 'self'; %s; "
            "script-src-attr 'none'; style-src 'self'; "
            "img-src 'self' data:; font-src 'self'; connect-src 'none'; "
            "form-action 'none'; object-src 'none'; base-uri 'self'" % script_src)


CSP = csp_for()  # 无内联脚本的页面（如 404）使用


def reg(page, aid):
    ANCHORS.setdefault(page, set()).add(aid)


def w(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def strip_tags(s):
    # 先剥离标签，再完整解码 HTML 实体（&lt; / &gt; / &quot; / &#39; 等），
    # 避免搜索索引与结构化数据里残留 &lt; 这类实体字面量；渲染时由前端再转义。
    return html.unescape(re.sub(r"<[^>]+>", "", str(s or ""))).strip()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ===========================================================================
# 1. 原创 SVG 插图
# ===========================================================================
print("[1/7] 生成原创 SVG 插图 …")
for name, svg in art.all_art().items():
    w(os.path.join(IMG, name), svg)
# PNG 版社交分享封面：与 SVG 同源设计，兼容不支持 SVG 预览的分享平台
art.og_cover_png(os.path.join(IMG, "og-cover.png"))
SVG_FILES = sorted(f for f in os.listdir(IMG) if f.endswith(".svg"))
STATIC_IMG = ["assets/img/" + f for f in SVG_FILES] + ["assets/img/og-cover.png"]

# ===========================================================================
# 2. 结构化数据导出（JSON / CSV / data.js）
# ===========================================================================
print("[2/7] 导出离线数据集 …")

DATA_DICT = [
    {"field": "id", "type": "字符串", "meaning": "条目锚点标识，小写英文与短横线", "rule": "用于定位条目与生成链接"},
    {"field": "cn / term / title / q", "type": "字符串", "meaning": "条目的中文名称或问题", "rule": "原创概述，不含第三方原文"},
    {"field": "latin / en", "type": "字符串", "meaning": "拉丁学名或英文对应词", "rule": "学名为事实性信息，分类系统可能修订"},
    {"field": "place / cat", "type": "字符串", "meaning": "分类位置或条目归类", "rule": "用于筛选与分组"},
    {"field": "region / distribution", "type": "字符串", "meaning": "概括性分布描述", "rule": "只写大区与倾向，不给精确分布点"},
    {"field": "size", "type": "字符串", "meaning": "工蚁体长概括范围", "rule": "一律带“约”，不作为鉴定依据"},
    {"field": "look / feat / def / text / a", "type": "字符串", "meaning": "辨识要点、结构特征、释义或解答", "rule": "本站原创撰写"},
    {"field": "habit / nest / tip / note", "type": "字符串", "meaning": "习性、巢穴、观察提示或补充说明", "rule": "涉安全类群只给远观建议"},
    {"field": "tags", "type": "字符串数组", "meaning": "筛选标签", "rule": "可多值"},
    {"field": "kind", "type": "枚举", "meaning": "species=种级 / genus=属级概述", "rule": "避免把属级特征误作种级结论"},
    {"field": "record_id / date_time / place_label", "type": "字符串", "meaning": "观察记录的建议字段（仅示例）", "rule": "记录保存在用户本机，本站不收集"},
    {"field": "version / updated", "type": "字符串", "meaning": "数据集版本与发布日期", "rule": "引用时建议一并标注"},
    {"field": "sha256", "type": "字符串", "meaning": "文件校验和", "rule": "用于确认依据的具体版本"},
]

dataset = {
    "meta": {
        "name": "昆虫蚂蚁 离线科普数据集",
        "version": VERSION,
        "updated": UPDATED,
        "license_data": SITE["data_license"],
        "license_content": SITE["license"],
        "domain": DOMAIN,
        "description": "本站全部结构化科普数据，随站点离线分发，可自由复用。",
        "generator": "tools/build.py（原创数据与正文源文件）",
        "note": "所有文字为原创概述；学名与分类阶元为事实性信息；数值为概括性表述，不作鉴定依据。",
        "counts": {
            "pages": len(ORDER),
            "species": len(CD.SPECIES),
            "glossary": len(CD.GLOSSARY),
            "faq": len(CD.FAQ),
            "timeline": len(CD.TIMELINE),
            "anatomy": len(CD.ANATOMY),
            "behaviors": len(CD.BEHAVIORS),
            "subfamilies": len(CD.SUBFAMILIES),
            "eco_links": len(CD.ECO_LINKS),
            "nest_types": len(CD.NEST_TYPES),
            "svg": len(SVG_FILES),
        },
    },
    "data_dictionary": DATA_DICT,
    "species": CD.SPECIES,
    "glossary": CD.GLOSSARY,
    "faq": CD.FAQ,
    "timeline": CD.TIMELINE,
    "anatomy": CD.ANATOMY,
    "behaviors": CD.BEHAVIORS,
    "subfamilies": CD.SUBFAMILIES,
    "eco_links": CD.ECO_LINKS,
    "nest_types": CD.NEST_TYPES,
    "observe_fields": CD.OBSERVE_FIELDS,
}

w(os.path.join(DATA, "antplanet.com-dataset.json"),
  json.dumps(dataset, ensure_ascii=False, indent=2) + "\n")

CSV_SPEC = [
    ("species.csv", CD.SPECIES, ["id", "kind", "cn", "latin", "place", "region", "size", "look", "habit", "nest", "tip", "tags"]),
    ("glossary.csv", CD.GLOSSARY, ["id", "term", "en", "cat", "def", "see"]),
    ("faq.csv", CD.FAQ, ["id", "cat", "q", "a", "myth"]),
    ("timeline.csv", CD.TIMELINE, ["era", "stage", "title", "text", "tag"]),
    ("anatomy.csv", CD.ANATOMY, ["id", "part", "en", "where", "feat", "fn"]),
    ("behaviors.csv", CD.BEHAVIORS, ["id", "title", "en", "text", "key"]),
    ("subfamilies.csv", CD.SUBFAMILIES, ["id", "cn", "latin", "feat", "rep", "note"]),
    ("eco_links.csv", CD.ECO_LINKS, ["id", "title", "text", "role"]),
    ("nest_types.csv", CD.NEST_TYPES, ["id", "title", "text", "feat"]),
    ("observe_fields.csv", CD.OBSERVE_FIELDS, ["field", "type", "desc", "req"]),
]
for fn, rows, cols in CSV_SPEC:
    with open(os.path.join(DATA, fn), "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(cols)
        for r in rows:
            wr.writerow(["、".join(r.get(c, [])) if isinstance(r.get(c), list) else r.get(c, "") for c in cols])

# 搜索索引（全部本地，供 site.js 使用）
SEARCH = []
for slug in ORDER:
    p = PAGES.get(slug)
    if not p:
        continue
    SEARCH.append({"kind": "页面", "title": p["title"], "text": p["desc"] + " " + p["lead"],
                   "url": slug + ".html"})
for slug, p in PAGES.items():
    for sec in p["sections"]:
        reg(slug, sec["id"])
        first = strip_tags(sec["paras"][0]) if sec.get("paras") else ""
        SEARCH.append({"kind": "章节", "title": sec["h"], "text": first[:150],
                       "url": slug + ".html#" + sec["id"]})
        SECTION_INDEX.append((slug, sec["id"], sec["h"], first[:150]))
for s in CD.SPECIES:
    SEARCH.append({"kind": "图鉴", "title": s["cn"] + " " + s["latin"],
                   "text": s["look"] + " " + s["habit"], "url": "species.html#" + s["id"]})
for g in CD.GLOSSARY:
    SEARCH.append({"kind": "术语", "title": g["term"] + " " + g["en"], "text": g["def"],
                   "url": "glossary.html#" + g["id"]})
for f in CD.FAQ:
    SEARCH.append({"kind": "辨析", "title": f["q"], "text": f["a"], "url": "faq.html#" + f["id"]})
for i, t in enumerate(CD.TIMELINE, 1):
    SEARCH.append({"kind": "年表", "title": t["era"] + " " + t["title"], "text": t["text"],
                   "url": "timeline.html#tl-%02d" % i})
for b in CD.BEHAVIORS:
    SEARCH.append({"kind": "行为", "title": b["title"], "text": b["text"], "url": "behavior.html#bh-" + b["id"]})
for n in CD.NEST_TYPES:
    SEARCH.append({"kind": "巢型", "title": n["title"], "text": n["text"], "url": "nests.html#nest-" + n["id"]})
for e in CD.ECO_LINKS:
    SEARCH.append({"kind": "生态", "title": e["title"], "text": e["text"], "url": "ecology.html#eco-" + e["id"]})
for s in CD.SUBFAMILIES:
    SEARCH.append({"kind": "亚科", "title": s["cn"] + " " + s["latin"], "text": s["feat"],
                   "url": "subfamilies.html#sf-" + s["id"]})

ap = {"site": SITE, "nav": CD.NAV, "search": SEARCH}
w(os.path.join(JS, "data.js"),
  "/* 昆虫蚂蚁 离线数据（构建生成，CC0 1.0）。请勿手工编辑；源文件见 tools/content_data.py */\n"
  "window.AP = " + json.dumps(ap, ensure_ascii=False, separators=(",", ":")) + ";\n")

# site.js 是手工维护的静态文件，但版本/日期兜底值随构建从单一真相源注入，
# 避免每次升版都要手改兜底值（仅在 data.js 未加载时才用到这两个兜底）。
_sj_path = os.path.join(JS, "site.js")
with open(_sj_path, "r", encoding="utf-8") as _f:
    _sj = _f.read()
_sj = re.sub(r'(var VERSION = SITE\.version \|\| ")[^"]*(")',
             lambda m: m.group(1) + VERSION + m.group(2), _sj)
_sj = re.sub(r'(var UPDATED = SITE\.updated \|\| ")[^"]*(")',
             lambda m: m.group(1) + UPDATED + m.group(2), _sj)
w(_sj_path, _sj)

# 校验和（覆盖数据文件与静态资源，不含 HTML，避免循环依赖）
for fn in sorted(os.listdir(DATA)):
    if fn.endswith((".json", ".csv")):
        SHA_ROWS.append(("data/" + fn, sha256(os.path.join(DATA, fn))))
for rel in ["assets/js/data.js", "assets/js/site.js", "assets/css/site.css"] + STATIC_IMG:
    SHA_ROWS.append((rel, sha256(os.path.join(ROOT, rel))))

DATASET_FILES = [
    ("antplanet.com-dataset.json", "JSON", "完整数据集：全部条目 + 元数据 + 字段字典", "程序读取、归档、二次开发", "data/antplanet.com-dataset.json"),
    ("species.csv", "CSV", "常见类群图鉴（种级 / 属级概述）", "教学表格、图鉴底稿、引用清单", "data/species.csv"),
    ("glossary.csv", "CSV", "术语表（中文 / 英文 / 分类 / 释义）", "词表、讲义、字幕校对", "data/glossary.csv"),
    ("faq.csv", "CSV", "常见误解辨析（问题 / 解答 / 误读来源）", "问答、辟谣内容、视频脚本", "data/faq.csv"),
    ("timeline.csv", "CSV", "演化与研究年表", "时间轴、展板、课程脉络", "data/timeline.csv"),
    ("anatomy.csv", "CSV", "身体结构部位与功能", "标注图、解剖讲义", "data/anatomy.csv"),
    ("behaviors.csv", "CSV", "行为与通讯条目", "行为清单、观察记录参照", "data/behaviors.csv"),
    ("subfamilies.csv", "CSV", "蚁科主要亚科对照", "分类入门、检索表底稿", "data/subfamilies.csv"),
    ("eco_links.csv", "CSV", "生态关系条目", "生态关系图、科普讲义", "data/eco_links.csv"),
    ("nest_types.csv", "CSV", "巢型与结构条目", "巢穴对照、建筑类比", "data/nest_types.csv"),
    ("observe_fields.csv", "CSV", "观察记录建议字段", "自制记录表、公众科学模板", "data/observe_fields.csv"),
    ("assets/js/data.js", "JS", "站内交互用数据副本（内联，file:// 可用）", "离线浏览、本地搜索与筛选", "assets/js/data.js"),
    ("SHA256SUMS.txt", "TXT", "全部数据与静态资源校验和", "核对版本、验证文件完整性", "SHA256SUMS.txt"),
]
SHA_MAP = {r[0]: r[1] for r in SHA_ROWS}

# ===========================================================================
# 3. 通用渲染组件
# ===========================================================================
def render_table(t):
    if not t or not t.get("rows"):
        return ""
    head = "".join("<th>%s</th>" % x for x in t["head"])
    rows = "".join("<tr>" + "".join("<td>%s</td>" % c for c in r) + "</tr>" for r in t["rows"])
    return '<div class="table-wrap"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (head, rows)


def render_cards(cards):
    if not cards:
        return ""
    out = ['<div class="cards">']
    for c in cards:
        k = '<div class="k">%s</div>' % c["k"] if c.get("k") else ""
        out.append('<div class="card"><h3>%s</h3><p>%s</p>%s</div>' % (c["t"], c["d"], k))
    out.append("</div>")
    return "".join(out)


def render_entries(items, prefix, renderer):
    out = ['<div class="entry-grid">']
    for it in items:
        aid = prefix + it["id"]
        reg(CUR_PAGE, aid)
        out.append(renderer(it, aid))
    out.append("</div>")
    return "".join(out)


def species_card(s, aid):
    tags = "".join('<span class="tag%s">%s</span>' % (" warn" if ("入侵" in t or "安全" in t or "螫针" in t) else "", html.escape(t)) for t in s["tags"])
    dl = "".join("<dt>%s</dt><dd>%s</dd>" % (k, v) for k, v in [
        ("分类", s["place"]), ("分布", s["region"]), ("体型", s["size"]),
        ("辨识", s["look"]), ("习性", s["habit"]), ("巢穴", s["nest"]), ("观察", s["tip"])])
    return ('<article class="entry species-card" id="%s"><h3>%s<span class="latin">%s</span></h3>'
            '<span class="cat">%s</span><div class="tags">%s</div><dl class="dl">%s</dl>'
            '<div class="foot"><button class="sec-btn" data-ref="%s|species.html#%s">引用</button>'
            '<button class="sec-btn" data-copy-link="species.html#%s">复制链接</button></div></article>'
            % (aid, html.escape(s["cn"]), html.escape(s["latin"]),
               "种级" if s["kind"] == "species" else "属级概述", tags, dl,
               html.escape(s["cn"]), aid, aid))


def glossary_card(g, aid):
    def see_link(x):
        label = ID_LABEL.get(x, x)
        if x in GLOSSARY_IDS:
            return '<a href="glossary.html#%s">%s</a>' % (x, html.escape(label))
        if x in SPECIES_IDS:
            return '<a href="species.html#%s">%s</a>' % (x, html.escape(label))
        return html.escape(label)
    see = "、".join(see_link(x) for x in g["see"][:3]) if g.get("see") else ""
    return ('<article class="entry" id="%s"><h3>%s</h3><span class="en">%s</span>'
            '<span class="cat">%s</span><p>%s</p><div class="see">相关：%s</div>'
            '<div class="foot"><button class="sec-btn" data-ref="%s|glossary.html#%s">引用</button>'
            '<button class="sec-btn" data-copy-link="glossary.html#%s">复制链接</button></div></article>'
            % (aid, html.escape(g["term"]), html.escape(g["en"]), html.escape(g["cat"]),
               html.escape(g["def"]), see, html.escape(g["term"]), aid, aid))


def behavior_card(b, aid):
    return ('<article class="entry" id="%s"><h3>%s</h3><span class="en">%s</span><p>%s</p>'
            '<div class="k">%s</div><div class="foot">'
            '<button class="sec-btn" data-ref="%s|behavior.html#%s">引用</button></div></article>'
            % (aid, html.escape(b["title"]), html.escape(b["en"]), html.escape(b["text"]),
               html.escape(b["key"]), html.escape(b["title"]), aid))


def nest_card(n, aid):
    return ('<article class="entry" id="%s"><h3>%s</h3><p>%s</p><div class="k">%s</div>'
            '<div class="foot"><button class="sec-btn" data-ref="%s|nests.html#%s">引用</button></div></article>'
            % (aid, html.escape(n["title"]), html.escape(n["text"]), html.escape(n["feat"]),
               html.escape(n["title"]), aid))


def eco_card(e, aid):
    return ('<article class="entry" id="%s"><h3>%s</h3><span class="cat">%s</span><p>%s</p>'
            '<div class="foot"><button class="sec-btn" data-ref="%s|ecology.html#%s">引用</button></div></article>'
            % (aid, html.escape(e["title"]), html.escape(e["role"]), html.escape(e["text"]),
               html.escape(e["title"]), aid))


def render_special(sec, slug):
    """处理数据驱动的章节标记，返回 HTML 片段。"""
    out = []
    if sec.get("anatomy_table"):
        rows = [["<b id=\"part-%s\">%s</b><br><span class=\"mono\">%s</span>" % (a["id"], html.escape(a["part"]), html.escape(a["en"])),
                 html.escape(a["where"]), html.escape(a["feat"]) + "<br><em>" + html.escape(a["fn"]) + "</em>"] for a in CD.ANATOMY]
        for a in CD.ANATOMY:
            reg(slug, "part-" + a["id"])
        out.append(render_table({"head": ["部位", "位置", "结构与功能"], "rows": rows}))
    if sec.get("subfamily_table"):
        rows = [["<b id=\"sf-%s\">%s</b><br><span class=\"mono\">%s</span>" % (s["id"], html.escape(s["cn"]), html.escape(s["latin"])),
                 html.escape(s["feat"]), html.escape(s["rep"]), html.escape(s["note"])] for s in CD.SUBFAMILIES]
        for s in CD.SUBFAMILIES:
            reg(slug, "sf-" + s["id"])
        out.append(render_table({"head": sec["table"]["head"], "rows": rows}))
    if sec.get("behavior_cards"):
        out.append(render_entries(CD.BEHAVIORS, "bh-", behavior_card))
    if sec.get("nest_cards"):
        out.append(render_entries(CD.NEST_TYPES, "nest-", nest_card))
    if sec.get("eco_cards"):
        out.append(render_entries(CD.ECO_LINKS, "eco-", eco_card))
    if sec.get("timeline_table"):
        out.append('<div class="tl">')
        for i, t in enumerate(CD.TIMELINE, 1):
            aid = "tl-%02d" % i
            reg(slug, aid)
            out.append('<div class="tl-item" id="%s"><div class="tl-era">%s · %s<span class="tl-tag">%s</span></div>'
                       '<h3>%s</h3><p>%s</p>'
                       '<div class="foot ft-tight"><button class="sec-btn" data-ref="%s|timeline.html#%s">引用此条</button>'
                       '<button class="sec-btn" data-copy-link="timeline.html#%s">复制链接</button></div></div>'
                       % (aid, html.escape(t["era"]), html.escape(t["stage"]), html.escape(t["tag"]),
                          html.escape(t["title"]), html.escape(t["text"]), html.escape(t["title"]), aid, aid))
        out.append("</div>")
    if sec.get("observe_fields"):
        rows = [["<code>%s</code>" % f["field"], html.escape(f["type"]), html.escape(f["desc"]), html.escape(f["req"])] for f in CD.OBSERVE_FIELDS]
        out.append(render_table({"head": ["字段", "类型", "含义", "必需性"], "rows": rows}))
    if sec.get("faq_list"):
        cats = ["全部"] + sorted(set(f["cat"] for f in CD.FAQ))
        chips = "".join('<button class="filter-chip" data-filter-chip="%s" aria-pressed="%s">%s</button>'
                        % (c, "true" if c == "全部" else "false", c) for c in cats)
        out.append('<div data-filter="faq"><div class="filterbar"><div class="filter-chips">%s</div>'
                   '<input type="search" data-filter-input placeholder="搜索问题或关键词…" aria-label="搜索辨析条目">'
                   '<span class="count" data-filter-count></span></div>' % chips)
        for f in CD.FAQ:
            reg(slug, f["id"])
            out.append('<details class="faq-item" id="%s" data-entry data-cat="%s" data-hay="%s">'
                       '<summary><span class="q">%s</span><span class="fcat">%s</span></summary>'
                       '<div class="faq-body"><p>%s</p><p class="myth">误读来源：%s</p>'
                       '<div class="foot ft-row">'
                       '<button class="sec-btn" data-ref="%s|faq.html#%s">引用此条</button>'
                       '<button class="sec-btn" data-copy-link="faq.html#%s">复制链接</button></div></div></details>'
                       % (f["id"], html.escape(f["cat"]), html.escape(f["q"] + " " + f["a"] + " " + f["myth"]),
                          html.escape(f["q"]), html.escape(f["cat"]), html.escape(f["a"]),
                          html.escape(f["myth"]), html.escape(f["q"]), f["id"], f["id"]))
        out.append("</div>")
    if sec.get("anchor_table"):
        ns = [("index", "首页区块", "index.html#start"), ("taxonomy", "分类与演化章节", "taxonomy.html#tree"),
              ("anatomy", "结构部位 part-*", "anatomy.html#part-petiole"),
              ("subfamilies", "亚科 sf-*", "subfamilies.html#sf-formicinae"),
              ("society", "社会章节", "society.html#eusociality"),
              ("lifecycle", "生活史章节", "lifecycle.html#metamorphosis"),
              ("behavior", "行为 bh-*", "behavior.html#bh-trail"),
              ("nests", "巢型 nest-*", "nests.html#nest-soil"),
              ("ecology", "生态 eco-*", "ecology.html#eco-predation"),
              ("species", "图鉴类群 id", "species.html#camponotus-japonicus"),
              ("timeline", "年表 tl-01…", "timeline.html#tl-01"),
              ("observe", "观察章节", "observe.html#record"),
              ("glossary", "术语 id", "glossary.html#eusociality"),
              ("faq", "辨析 faq-*", "faq.html#faq-termite"),
              ("cite", "引用与数据章节", "cite.html#how-to-cite"),
              ("about", "合规声明章节", "about.html#originality")]
        rows = [["<a href=\"%s\">%s</a>" % (u.split("#")[0], n), html.escape(ns2), "<code>%s</code>" % u] for n, ns2, u in ns]
        out.append(render_table({"head": sec["table"]["head"], "rows": rows}))
    if sec.get("dataset_table"):
        rows = []
        for fn, fmt, desc, use, path in DATASET_FILES:
            s = SHA_MAP.get(path, "")
            link = '<a class="file-link" href="%s" download>%s</a>' % (path, fn)
            if fn == "SHA256SUMS.txt":
                link = '<a class="file-link" href="%s">%s</a>' % (path, fn)
            rows.append([link, fmt, html.escape(desc), html.escape(use) +
                         ('<br><span class="sha">SHA-256 %s…</span>' % s[:16] if s else "")])
        out.append(render_table({"head": sec["table"]["head"], "rows": rows}))
    if sec.get("dict_table"):
        rows = [["<code>%s</code>" % d["field"], html.escape(d["type"]), html.escape(d["meaning"]), html.escape(d["rule"])] for d in DATA_DICT]
        out.append(render_table({"head": sec["table"]["head"], "rows": rows}))
    return "".join(out)


def render_section(sec, slug):
    reg(slug, sec["id"])
    out = ['<section class="section" id="%s">' % sec["id"]]
    out.append('<h2>%s<span class="sec-actions">'
               '<button class="sec-btn" data-copy-link="%s.html#%s">复制链接</button>'
               '<button class="sec-btn" data-ref="%s|%s.html#%s">引用</button>'
               '</span></h2>' % (html.escape(sec["h"]), slug, sec["id"],
                                 html.escape(sec["h"]), slug, sec["id"]))
    for p in sec.get("paras", []):
        out.append("<p>%s</p>" % p)
    if sec.get("figure"):
        out.append('<figure class="figure"><img src="assets/img/%s" alt="%s" loading="lazy">'
                   '<figcaption>%s · <a href="assets/img/%s" download>下载 SVG 矢量图</a></figcaption></figure>'
                   % (sec["figure"], html.escape(sec.get("figure_alt", "")),
                      html.escape(sec.get("figure_cap", "")), sec["figure"]))
    if sec.get("cards"):
        out.append(render_cards(sec["cards"]))
    if sec.get("bullets"):
        out.append('<ul class="bullets">' + "".join("<li>%s</li>" % b for b in sec["bullets"]) + "</ul>")
    if sec.get("table") and not any(sec.get(k) for k in ["anatomy_table", "subfamily_table", "anchor_table", "dataset_table", "dict_table"]):
        out.append(render_table(sec["table"]))
    if sec.get("note"):
        n = sec["note"]
        cls = "note green" if len(n) > 2 and n[2] == "green" else "note"
        out.append('<div class="%s"><b>%s</b><p>%s</p></div>' % (cls, html.escape(n[0]), n[1]))
    out.append(render_special(sec, slug))
    if slug == "cite" and sec["id"] == "how-to-cite":
        out.append('''<div class="cite-tool" id="cite-tool">
<div class="row"><div><label for="cite-title">条目 / 页面标题</label><input id="cite-title" type="text" value="常见误解辨析：%d 个最值得澄清的问题"></div>
<div><label for="cite-url">页面或锚点（相对路径即可）</label><input id="cite-url" type="text" value="faq.html#faq-termite"></div></div>
<div class="row"><div><label for="cite-fmt">引用格式</label><select id="cite-fmt">
<option value="bibtex">BibTeX</option><option value="apa">APA</option>
<option value="gbt">GB/T 7714</option><option value="plain">纯文本</option></select></div>
<div><label>说明</label><p class="note-sm">自动填入站点名、版本号与当前访问日期；全部在本机生成，不发送任何数据。</p></div></div>
<label>生成结果</label><div class="cite-out" id="cite-out"></div>
<div class="btn-row"><button class="btn" id="cite-copy" type="button">复制引用文本</button>
<a class="btn ghost" href="data/antplanet.com-dataset.json" download>下载完整数据集</a></div></div>''' % len(CD.FAQ))
    out.append("</section>")
    return "".join(out)


# ===========================================================================
# 4. 页面外壳
# ===========================================================================
def nav_html(slug):
    out = ['<nav class="top-nav" id="top-nav" aria-label="主导航">']
    for g in CD.NAV:
        out.append('<details class="nav-group"><summary>%s</summary><div class="nav-menu">' % g["group"])
        for s, t in g["items"]:
            cur = ' aria-current="page"' if s == slug else ""
            out.append('<a href="%s.html"%s>%s</a>' % (s, cur, t))
        out.append("</div></details>")
    out.append("</nav>")
    return "".join(out)


def noscript_nav_html(slug):
    """禁用 JS 时的静态导航：移动端 .top-nav 依赖脚本展开，此块保证无脚本仍可导航。"""
    groups = []
    for g in CD.NAV:
        links = []
        for s, t in g["items"]:
            cur = ' aria-current="page"' if s == slug else ""
            links.append('<a href="%s.html"%s>%s</a>' % (s, cur, html.escape(t)))
        groups.append('<div class="ns-group"><b>%s</b><div class="ns-links">%s</div></div>'
                      % (html.escape(g["group"]), "".join(links)))
    return ('<noscript><nav class="ns-nav" aria-label="无脚本导航"><div class="wrap">'
            '<b class="ns-title">JavaScript 未启用，可通过以下链接浏览全站：</b>%s'
            '</div></nav></noscript>' % "".join(groups))


def toc_html(sections):
    if not sections:
        return ""
    out = ['<aside class="side" aria-label="本页目录"><div class="side-box"><h2>本页目录</h2><ol>']
    for s in sections:
        out.append('<li><a href="#%s">%s</a></li>' % (s["id"], html.escape(s["h"])))
    out.append('</ol><div class="side-tag">每个条目都有稳定锚点<br>可单独复制链接或引用</div></div></aside>')
    return "".join(out)


def jsonld(slug, page, sections):
    base = DOMAIN + "/" + (slug + ".html" if slug != "index" else "")
    ld = [
        {"@context": "https://schema.org", "@type": "WebSite", "name": SITE["name"],
         "alternateName": SITE["name_en"], "url": DOMAIN + "/", "description": SITE["description"],
         "inLanguage": "zh-CN", "license": DOMAIN + "/cite.html#license",
         "publisher": {"@type": "Organization", "name": SITE["name"], "url": DOMAIN}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "首页", "item": DOMAIN + "/"},
            {"@type": "ListItem", "position": 2, "name": page["title"], "item": base}]},
    ]
    art_obj = {"@context": "https://schema.org", "@type": "Article",
               "headline": page["title"], "description": page["desc"], "url": base,
               "inLanguage": "zh-CN", "datePublished": UPDATED, "dateModified": UPDATED,
               "author": {"@type": "Organization", "name": SITE["name"]},
               "publisher": {"@type": "Organization", "name": SITE["name"]},
               "license": DOMAIN + "/cite.html#license", "isAccessibleForFree": True,
               "keywords": page["keywords"],
               "articleSection": [s["h"] for s in sections]}
    ld.append(art_obj)
    if slug == "faq":
        ld.append({"@context": "https://schema.org", "@type": "FAQPage",
                   "mainEntity": [{"@type": "Question", "name": f["q"],
                                   "acceptedAnswer": {"@type": "Answer", "text": strip_tags(f["a"])}} for f in CD.FAQ]})
    if slug == "glossary":
        ld.append({"@context": "https://schema.org", "@type": "DefinedTermSet",
                   "name": "昆虫蚂蚁术语表", "url": base, "inLanguage": "zh-CN",
                   "hasDefinedTerm": [{"@type": "DefinedTerm", "name": g["term"],
                                       "description": g["def"], "url": base + "#" + g["id"]} for g in CD.GLOSSARY]})
    if slug in ("cite", "about", "index"):
        ld.append({"@context": "https://schema.org", "@type": "Dataset",
                   "name": "昆虫蚂蚁 离线科普数据集", "description": dataset["meta"]["description"],
                   "url": DOMAIN + "/data/antplanet.com-dataset.json", "version": VERSION,
                   "datePublished": UPDATED, "inLanguage": "zh-CN",
                   "license": DOMAIN + "/cite.html#license", "isAccessibleForFree": True,
                   "creator": {"@type": "Organization", "name": SITE["name"]},
                   "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json",
                                     "contentUrl": DOMAIN + "/data/antplanet.com-dataset.json"}]})
    if slug == "species":
        ld.append({"@context": "https://schema.org", "@type": "CollectionPage", "name": page["title"],
                   "url": base, "isAccessibleForFree": True,
                   "mainEntity": {"@type": "ItemList", "numberOfItems": len(CD.SPECIES),
                                  "itemListElement": [{"@type": "ListItem", "position": i,
                                                       "name": s["cn"] + " (" + s["latin"] + ")",
                                                       "url": base + "#" + s["id"]}
                                                      for i, s in enumerate(CD.SPECIES, 1)]}})
    return json.dumps(ld, ensure_ascii=False, indent=None).replace("</", "<\\/")


def shell(slug, page, body, sections, extra_head=""):
    title = page["title"] + " · 昆虫蚂蚁" if slug != "index" else "昆虫蚂蚁 · 公益科普"
    canonical = DOMAIN + "/" + (slug + ".html" if slug != "index" else "")
    ogimg = DOMAIN + "/assets/img/og-cover.png"
    if slug == "index":
        main_block = '<main id="main">%s</main>' % body
    else:
        main_block = ('<div class="wrap"><div class="page-grid">%s'
                      '<main class="article" id="main">%s</main></div></div>'
                      % (toc_html(sections), body))
    ld = jsonld(slug, page, sections)
    csp = csp_for(ld)
    return """<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<meta name="description" content="%s">
<meta name="keywords" content="%s">
<meta name="author" content="昆虫蚂蚁">
<meta name="robots" content="index,follow,max-snippet:-1,max-image-preview:large">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#b85c15">
<link rel="canonical" href="%s">
<link rel="icon" type="image/svg+xml" href="assets/img/favicon.svg">
<link rel="alternate icon" href="assets/img/favicon.svg">
<link rel="manifest" href="site.webmanifest">
<link rel="stylesheet" href="assets/css/site.css">
<meta http-equiv="Content-Security-Policy" content="%s">
<meta property="og:type" content="website">
<meta property="og:site_name" content="昆虫蚂蚁">
<meta property="og:title" content="%s">
<meta property="og:description" content="%s">
<meta property="og:url" content="%s">
<meta property="og:image" content="%s">
<meta property="og:locale" content="zh_CN">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%s">
<meta name="twitter:description" content="%s">
<meta name="twitter:image" content="%s">
<script type="application/ld+json">%s</script>
%s
</head>
<body data-page="%s" data-title="%s">
<div id="progress" aria-hidden="true"></div>
<a class="skip" href="#main">跳到正文</a>
<header class="site-head">
 <div class="head-inner">
  <a class="brand" href="index.html"><img src="assets/img/logo.svg" alt="昆虫蚂蚁标识"><span class="brand-txt"><b>昆虫蚂蚁</b><small>公益 · 非商业科普</small></span></a>
  %s
  <div class="head-tools">
   <button class="icon-btn" id="search-open" type="button" aria-label="全站搜索" title="全站搜索（/ 或 Ctrl+K）"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="M16 16 L21 21"/></svg></button>
   <button class="icon-btn" id="theme-btn" type="button" aria-label="切换主题" title="切换深浅色主题"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path class="i-moon" d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/><path class="i-sun" d="M12 4v2m0 12v2M4 12h2m12 0h2M6.3 6.3l1.4 1.4m8.6 8.6l1.4 1.4m0-11.4l-1.4 1.4M7.7 16.3l-1.4 1.4"/><circle class="i-sun" cx="12" cy="12" r="3.6"/></svg></button>
   <button class="icon-btn menu-toggle" id="menu-toggle" type="button" aria-label="展开导航" aria-expanded="false"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
  </div>
 </div>
</header>
%s
%s
<footer class="site-foot"><div class="wrap">
 <div class="foot-bottom">
  <span>© %s antplanet.com · 版本 v%s　·　内容 %s　·　数据 %s</span>
  <span class="foot-lic"><a href="about.html">关于本站</a><a href="cite.html">引用与数据</a><a href="cite.html#license">使用许可</a><a href="about.html#privacy">隐私与安全</a><a href="about.html#disclaimer">免责声明</a><a href="about.html#contact" title="反馈邮箱：antplanet@163.com">纠错反馈</a></span>
 </div>
</div></footer>
<div class="search-overlay" id="search-overlay" role="dialog" aria-modal="true" aria-label="全站搜索"><div class="search-box">
 <div class="search-top"><svg class="search-ico" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="M16 16 L21 21"/></svg><input id="search-input" type="search" placeholder="搜索全站：术语、类群、行为、辨析…" autocomplete="off" aria-label="搜索关键词"><button class="sec-btn" type="button" id="search-close">Esc</button></div>
 <div class="search-hint" id="search-hint">本地索引 · 无任何网络请求</div>
 <div class="search-results" id="search-results"></div></div></div>
<div id="toast" role="status" aria-live="polite"></div>
<button class="icon-btn" id="totop" type="button" aria-label="回到顶部" title="回到顶部">↑</button>
<script src="assets/js/data.js"></script>
<script src="assets/js/site.js"></script>
</body></html>
""" % (html.escape(title), html.escape(page["desc"]), html.escape(page["keywords"]),
       canonical, csp, html.escape(title), html.escape(page["desc"]), canonical, ogimg,
       html.escape(title), html.escape(page["desc"]), ogimg, ld, extra_head,
       slug, html.escape(page["title"]), nav_html(slug), noscript_nav_html(slug), main_block,
       UPDATED[:4], VERSION,
       SITE["license"], SITE["data_license"])


# ===========================================================================
# 5. 生成内容页
# ===========================================================================
print("[3/7] 生成内容页 …")
CUR_PAGE = ""


def build_content_page(slug):
    """构建一个常规内容页。供首轮生成与 cite 页哈希回填复用。"""
    global CUR_PAGE
    CUR_PAGE = slug
    p = PAGES[slug]
    head = ('<div class="page-head"><h1>%s</h1><p class="lead">%s</p><div class="meta-row">'
            '<span class="chip accent">原创内容</span><span class="chip green">%s</span>'
            '<span class="chip">v%s · 整理于 %s</span><span class="chip">可署名引用</span>'
            '</div></div>') % (html.escape(p["title"]), html.escape(p["lead"]),
                               "CC BY 4.0", VERSION, UPDATED)
    body = head + "".join(render_section(s, slug) for s in p["sections"])
    body = body.replace("{{VER}}", "v" + VERSION).replace("{{UPDATED}}", UPDATED)
    w(os.path.join(ROOT, slug + ".html"), shell(slug, p, body, p["sections"]))


for slug in ORDER:
    if slug in ("index", "species", "glossary"):
        continue
    build_content_page(slug)

# ===========================================================================
# 6. 数据驱动页：图鉴 / 术语表
# ===========================================================================
print("[4/7] 生成图鉴与术语表 …")

species_page = {
    "title": "常见类群图鉴：23 个可对照观察的类群",
    "desc": "以种级与属级概述分开标注的方式，整理 23 个常见或代表性的蚂蚁类群，含拉丁学名、分类位置、概括分布、体型、辨识要点、习性、巢穴与观察提示，可筛选可引用。",
    "keywords": "蚂蚁图鉴,常见蚂蚁,蚂蚁种类,日本弓背蚁,红火蚁,织叶蚁,收获蚁,大头蚁,切叶蚁,拉丁学名",
    "lead": "这不是一份鉴定检索表，而是一份<strong>观察对照表</strong>。为避免把外观相似误写成确切断言，每个条目都明确标注“种级”或“属级概述”；体型与分布一律用概括性表述。遇到具螫针或入侵类群，请只做远观。",
    "sections": [],
}
sp_sections = [
    {"id": "intro", "h": "一、怎么使用这份图鉴", "paras": [
        "建议按“先看体型与颜色 → 再看腹柄与品级 → 最后看巢位与行为”的顺序对照。若手头只有一张照片，记录到属或<a href=\"glossary.html#morphospecies\">形态种</a>已经足够；精确到种通常需要显微特征、标本与专业检索表。",
        "所有条目的 <code>id</code> 都是稳定锚点，例如 <code>species.html#camponotus-japonicus</code>，可直接引用。完整字段也可在<a href=\"cite.html#dataset\">离线数据集</a>中下载（JSON / CSV）。"],
     "note": ("安全提示", "标注“入侵类群”“螫针”“安全提示”的条目只作知识介绍。本站不提供采集、饲养、灭杀与活体交易信息；被螫后有明显不适请及时就医，并遵循当地专业部门指引。")},
    {"id": "catalog", "h": "二、全部类群（可筛选）", "paras": ["按标签或关键词筛选；点击条目的“引用”可获得 BibTeX / APA / GB/T 7714 / 纯文本四种格式。"], "species_grid": True},
    {"id": "reading", "h": "三、三条对照阅读路线", "paras": ["把图鉴和正文对照着看，理解会快很多："],
     "bullets": [
         "<strong>看品级差异</strong>：<a href=\"species.html#pheidole-spp\">大头蚁属</a> / <a href=\"species.html#atta-cephalotes\">切叶蚁</a> → <a href=\"society.html#division\">分工机制</a>。",
         "<strong>看巢型差异</strong>：<a href=\"species.html#oecophylla-smaragdina\">黄猄蚁</a> / <a href=\"species.html#camponotus-spp\">弓背蚁属</a> / <a href=\"species.html#formica-spp\">蚁属</a> → <a href=\"nests.html#types\">八种巢型</a>。",
         "<strong>看生存策略差异</strong>：<a href=\"species.html#harpegnathos-venator\">猎镰猛蚁</a> / <a href=\"species.html#dorylus-orientalis\">东方行军蚁</a> / <a href=\"species.html#messor-aciculatus\">针毛收获蚁</a> → <a href=\"behavior.html#catalog\">行为清单</a>。"]},
    {"id": "disclaimer", "h": "四、分类与数值说明", "paras": [
        "蚁科分类系统持续修订，学名与亚科归属可能变化；属级条目以 <code>spp.</code> 标注，表示该类群的概述性特征，不代表某个具体物种。体型为工蚁常见范围的概括，个体差异大，不能用于鉴定。",
        "分布只写大区与倾向，不提供精确分布点；涉及国内未见自然分布的境外代表性类群，条目中明确标注，并提醒不得引入或放生。详见<a href=\"about.html#disclaimer\">免责声明</a>与<a href=\"faq.html#faq-releasing\">放生辨析</a>。"]},
]
species_page["sections"] = sp_sections
PAGES["species"] = species_page
for s in sp_sections:
    reg("species", s["id"])
    SECTION_INDEX.append(("species", s["id"], s["h"], strip_tags(s["paras"][0])[:150]))
    SEARCH.append({"kind": "章节", "title": s["h"], "text": strip_tags(s["paras"][0])[:150],
                   "url": "species.html#" + s["id"]})

CUR_PAGE = "species"
chips_sp = "".join('<button class="filter-chip" data-filter-chip="%s" aria-pressed="%s">%s</button>'
                   % (c, "true" if c == "全部" else "false", c)
                   for c in ["全部", "城市常见", "属级概述", "境外类群", "入侵类群", "安全提示", "入门观察"])
sp_body = ('<div class="page-head"><h1>%s</h1>'
           '<p class="lead">%s</p><div class="meta-row"><span class="chip accent">23 个类群</span>'
           '<span class="chip green">稳定锚点</span><span class="chip">v%s · 整理于 %s</span></div></div>') % (
    html.escape(species_page["title"]), species_page["lead"], VERSION, UPDATED)
for s in sp_sections:
    if s.get("species_grid"):
        sp_body += ('<section class="section" id="%s"><h2>%s<span class="sec-actions">'
                    '<button class="sec-btn" data-copy-link="species.html#catalog">复制链接</button>'
                    '<button class="sec-btn" data-ref="%s|species.html#catalog">引用</button></span></h2>'
                    '<p>%s</p><div data-filter="species"><div class="filterbar"><div class="filter-chips">%s</div>'
                    '<input type="search" data-filter-input placeholder="搜索中文名、学名或特征…" aria-label="搜索类群">'
                    '<span class="count" data-filter-count></span></div><div class="entry-grid">'
                    % (s["id"], html.escape(s["h"]), html.escape(s["h"]), s["paras"][0], chips_sp))
        for sp in CD.SPECIES:
            aid = sp["id"]
            reg("species", aid)
            hay = html.escape(" ".join([sp["cn"], sp["latin"], sp["look"], sp["habit"], sp["region"]] + sp["tags"]))
            cat = "、".join(sp["tags"])
            sp_body += ('<div data-entry data-cat="%s" data-hay="%s">' % (html.escape(cat), hay)
                        + species_card(sp, aid) + "</div>")
            # 搜索索引已在数据阶段写入，此处不重复追加
        sp_body += "</div></div></section>"
    else:
        sp_body += render_section(s, "species")
w(os.path.join(ROOT, "species.html"), shell("species", species_page, sp_body, sp_sections))

# ---- 术语表 ----
glossary_page = {
    "title": "蚂蚁学术语表：116 条可引用释义",
    "desc": "按分类、社会、形态、发育、行为、通讯、导航、生态、生理、研究、数据与辨析归类的蚂蚁学术语表，每条含中文名、英文对应词、原创释义、相关术语与稳定锚点，支持筛选与搜索。",
    "keywords": "蚂蚁术语表,蚁学术语,myrmecology,真社会性,信息素,腹柄,交哺,路径积分,蚁播,DefinedTermSet",
    "lead": "术语表的价值在于“可查、可引、可校对”。每条释义都是本站原创撰写的概括性表述，附英文对应词与相关条目，并配有永不变的锚点；整表已标记为 DefinedTermSet 结构化数据，便于搜索引擎与知识类工具理解。",
    "sections": [],
}
gl_sections = [
    {"id": "intro", "h": "一、怎么用这份术语表", "paras": [
        "按上方分类筛选或直接搜索关键词即可；每条的 <code>id</code> 就是稳定锚点，例如 <code>glossary.html#eusociality</code>。教师与内容创作者可以直接引用单条释义，不必整页转载。",
        "释义刻意保持简洁，正文中的机制解释请回到相应章节；涉及仍在讨论的概念（如真社会性起源），本站只列常见解释框架，不写成定论。"],
     "note": ("引用建议", "引用术语时建议使用具体锚点而非首页链接，并按<a href=\"cite.html#how-to-cite\">引用格式</a>标注版本号与访问日期；机器可读版本见<a href=\"cite.html#dataset\">glossary.csv 数据集</a>。")},
    {"id": "list", "h": "二、全部术语（可筛选）", "paras": ["每条术语含中文名、英文对应词、分类、原创释义与相关条目。"], "glossary_grid": True},
    {"id": "groups", "h": "三、按主题快速定位", "paras": ["如果是在写文章或备课，下面几条路径最常用："],
     "bullets": [
         "<strong>分类与辨析</strong>：<a href=\"glossary.html#formicidae\">蚁科</a>、<a href=\"glossary.html#waist\">细腰</a>、<a href=\"glossary.html#termite\">白蚁</a>。",
         "<strong>社会与品级</strong>：<a href=\"glossary.html#eusociality\">真社会性</a>、<a href=\"glossary.html#caste\">品级</a>、<a href=\"glossary.html#polymorphism\">多型现象</a>。",
         "<strong>通讯与自组织</strong>：<a href=\"glossary.html#pheromone\">信息素</a>、<a href=\"glossary.html#stigmergy\">留痕协调</a>、<a href=\"glossary.html#self-organization\">自组织</a>。",
         "<strong>生态关系</strong>：<a href=\"glossary.html#myrmecochory\">蚁播</a>、<a href=\"glossary.html#mutualism\">互利共生</a>、<a href=\"glossary.html#leafcutter\">切叶培菌</a>。",
         "<strong>数据复用</strong>：<a href=\"glossary.html#dataset\">数据集</a>、<a href=\"glossary.html#data-dictionary\">字段字典</a>、<a href=\"glossary.html#checksum\">校验和</a>。"]},
    {"id": "conventions", "h": "四、编写约定", "paras": [
        "释义中的“通常”“多为”“常见”并非含糊，而是刻意的科学表述：蚁科内部差异极大，几乎每条规律都有例外。英文对应词用于检索与跨语言对照，不代表中英术语在所有文献中一一对应。",
        "拉丁学名、分类阶元名称与基础事实属于事实性信息，本站不主张专有权利；但释义文字为原创撰写，采用 CC BY 4.0。整表数据（含 CSV）采用 CC0 1.0，可自由合并进你自己的词表或数据库。"]},
]
glossary_page["sections"] = gl_sections
PAGES["glossary"] = glossary_page
for s in gl_sections:
    reg("glossary", s["id"])
    SECTION_INDEX.append(("glossary", s["id"], s["h"], strip_tags(s["paras"][0])[:150]))
    SEARCH.append({"kind": "章节", "title": s["h"], "text": strip_tags(s["paras"][0])[:150],
                   "url": "glossary.html#" + s["id"]})

CUR_PAGE = "glossary"
cats = ["全部"] + sorted(set(g["cat"] for g in CD.GLOSSARY))
chips_gl = "".join('<button class="filter-chip" data-filter-chip="%s" aria-pressed="%s">%s</button>'
                   % (c, "true" if c == "全部" else "false", c) for c in cats)
gl_body = ('<div class="page-head"><h1>%s</h1>'
           '<p class="lead">%s</p><div class="meta-row"><span class="chip accent">%d 条术语</span>'
           '<span class="chip green">DefinedTermSet</span><span class="chip">v%s · 整理于 %s</span></div></div>') % (
    html.escape(glossary_page["title"]), glossary_page["lead"], len(CD.GLOSSARY), VERSION, UPDATED)
for s in gl_sections:
    if s.get("glossary_grid"):
        gl_body += ('<section class="section" id="%s"><h2>%s<span class="sec-actions">'
                    '<button class="sec-btn" data-copy-link="glossary.html#list">复制链接</button>'
                    '<button class="sec-btn" data-ref="%s|glossary.html#list">引用</button></span></h2>'
                    '<p>%s</p><div data-filter="glossary"><div class="filterbar"><div class="filter-chips">%s</div>'
                    '<input type="search" data-filter-input placeholder="搜索中文术语、英文或释义…" aria-label="搜索术语">'
                    '<span class="count" data-filter-count></span></div><div class="entry-grid">'
                    % (s["id"], html.escape(s["h"]), html.escape(s["h"]), s["paras"][0], chips_gl))
        for g in CD.GLOSSARY:
            aid = g["id"]
            reg("glossary", aid)
            hay = html.escape(" ".join([g["term"], g["en"], g["def"]] + g["see"]))
            gl_body += ('<div data-entry data-cat="%s" data-hay="%s">' % (html.escape(g["cat"]), hay)
                        + glossary_card(g, aid) + "</div>")
        gl_body += "</div></div></section>"
    else:
        gl_body += render_section(s, "glossary")
w(os.path.join(ROOT, "glossary.html"), shell("glossary", glossary_page, gl_body, gl_sections))

# 重新写 data.js（补上 species/glossary 章节索引）
w(os.path.join(JS, "data.js"),
  "/* 昆虫蚂蚁 离线数据（构建生成，CC0 1.0）。请勿手工编辑；源文件见 tools/content_data.py */\n"
  "window.AP = " + json.dumps({"site": SITE, "nav": CD.NAV, "search": SEARCH},
                              ensure_ascii=False, separators=(",", ":")) + ";\n")
SHA_MAP["assets/js/data.js"] = sha256(os.path.join(JS, "data.js"))
SHA_ROWS = [(p, h if p != "assets/js/data.js" else SHA_MAP[p]) for p, h in SHA_ROWS]

# data.js 的最终内容到此处才确定，其 SHA-256 也在此刻固定。
# cite 页数据集表展示该哈希，而它在第 5 步已用旧哈希生成过，
# 故用最终哈希重建一次，确保页面展示值与 SHA256SUMS.txt 一致。
build_content_page("cite")

# ===========================================================================
# 7. 首页
# ===========================================================================
print("[5/7] 生成首页与站点元数据 …")
home_page = {
    "title": "昆虫蚂蚁 · 公益科普",
    "desc": SITE["description"], "keywords": "蚂蚁,蚂蚁科普,昆虫科普,蚁科,真社会性,信息素,蚂蚁图鉴,蚂蚁术语表,公益科普,antplanet.com",
    "lead": SITE["tagline"], "sections": [],
}
counts = dataset["meta"]["counts"]
hero = """<section class="hero" id="start"><div class="wrap"><div class="hero-inner">
<div>
 <h1>认识昆虫蚂蚁，<br>从这一站开始</h1>
 <p class="lead">从分类演化、身体结构到社会品级、生活史、行为通讯、巢穴建筑与生态关系——一座系统、原创、离线的中文蚂蚁科普小站。</p>
 <div class="hero-cta"><a class="btn" href="taxonomy.html">从分类与演化开始 →</a></div>
</div>
</div></div></section>"""

disclaimer = """<div class="wrap"><aside class="home-disclaimer" aria-label="项目声明">
<span class="disc-tag">站点声明</span>
<p>这是一个独立的、非商业性的昆虫蚂蚁科普项目。本站内容由个人依据公开资料独立撰写整理，不隶属于、也不代表任何商业品牌或公司。</p>
<a href="about.html">关于本站 →</a>
</aside></div>"""

PAGE_BLURB = {
    "index": ("", "", ""),
    "taxonomy": ("分类与演化", "从生命之树的位置到白垩纪以来的深时脉络，讲清蚂蚁与蜂类的亲缘和区别。", "01"),
    "anatomy": ("身体结构", "头、中躯、腹柄、柄后腹与腺体系统，附原创标注图与功能对照表。", "02"),
    "subfamilies": ("蚁科亚科一览", "用腹柄节数、螫针有无与生活型，把常见支系整理成一张入门地图。", "03"),
    "society": ("社会与品级", "真社会性三条判据、四种品级、分工机制，以及“蚁后不下命令”的澄清。", "04"),
    "lifecycle": ("生活史", "完全变态四阶段、婚飞、闭巢建群、群落成长与越冬滞育。", "05"),
    "behavior": ("行为与通讯", "信息素、交哺、串联奔跑、同巢识别、导航与集体决策。", "06"),
    "nests": ("巢穴建筑", "八种巢型、功能分区、被动式调温，以及不需要蓝图的施工逻辑。", "07"),
    "ecology": ("生态与人类", "捕食、蜜露、蚁播、蚁栖植物、土壤扰动、生防价值与入侵影响。", "08"),
    "species": ("常见类群图鉴", "23 个可对照观察的类群，种级与属级概述分开标注，可筛选可引用。", "09"),
    "timeline": ("演化与研究年表", "从白垩纪化石到组学与公众科学的概括性时间轴，可逐条引用。", "10"),
    "observe": ("观察与记录", "最小装备、定点观察法、记录字段，以及不采集、不释放的伦理底线。", "11"),
    "glossary": ("术语表", "116 条原创释义，含英文对应词、分类、相关条目与稳定锚点。", "12"),
    "faq": ("常见误解辨析", "%d 个最值得澄清的问题：白蚁、蚁卵、蚁后、力气、冬眠与放生。" % len(CD.FAQ), "13"),
    "cite": ("引用与数据下载", "CC BY 4.0 / CC0、四种引用格式、离线 JSON 与 CSV 数据集、校验和。", "14"),
    "about": ("关于与合规声明", "公益定位、原创与版权合规、零第三方请求、隐私、免责与部署方式。", "15"),
}
# 按主题分组，只收录蚂蚁知识内容页；站点信息页（引用/关于）交由页脚链接承担
MAP_GROUPS = [
    ("认识蚂蚁", "从分类位置、身体构造到主要支系。", ["taxonomy", "anatomy", "subfamilies"]),
    ("社会生活", "品级分工、发育过程、信息交流与巢穴。", ["society", "lifecycle", "behavior", "nests"]),
    ("生态与图鉴", "生态角色、常见类群与研究时间轴。", ["ecology", "species", "timeline"]),
    ("实践与参考", "野外观察、术语释义与误解辨析。", ["observe", "glossary", "faq"]),
]
_map_pages = sum(len(slugs) for _, _, slugs in MAP_GROUPS)
_group_cards = []
for label, motto, slugs in MAP_GROUPS:
    links = "".join('<a href="%s.html">%s<span>→</span></a>' % (s, PAGE_BLURB[s][0]) for s in slugs)
    _group_cards.append('<section class="map-group"><h3>%s</h3><p>%s</p><div class="map-links">%s</div></section>'
                        % (label, motto, links))
_content_pages = len(ORDER) - 1
_info_pages = _content_pages - _map_pages
stats = """<div class="wrap"><div class="stats">
<div class="stat"><b>%d</b><span>内容页</span></div>
<div class="stat"><b>%d</b><span>术语条目</span></div>
<div class="stat"><b>%d</b><span>常见类群</span></div>
<div class="stat"><b>%d</b><span>误解辨析</span></div>
</div><p class="note-sm stats-note">口径：%d 个内容页 = %d 个知识页 + %d 个站点信息页（引用、关于）；连同首页共 %d 页。</p></div>""" % (
    _content_pages, len(CD.GLOSSARY), len(CD.SPECIES), len(CD.FAQ),
    _content_pages, _map_pages, _info_pages, len(ORDER))

maps = ('<div class="wrap"><div class="block-head"><div><h2>全站内容地图</h2>'
        '<p>%d 个知识页按四个主题组织，每页都有独立目录与稳定锚点。</p></div>'
        '<a href="sitemap.xml">查看站点地图 XML →</a></div><div class="map-groups">'
        % _map_pages) + "".join(_group_cards) + "</div></div>"

home_body = hero + disclaimer + stats + maps
w(os.path.join(ROOT, "index.html"), shell("index", home_page, home_body, []))

# ===========================================================================
# 8. 站点元数据
# ===========================================================================
print("[6/7] 生成 sitemap / robots / manifest / CITATION / SW / 校验和 …")

urls = []
for slug in ORDER:
    u = DOMAIN + "/" + ("" if slug == "index" else slug + ".html")
    pri = "1.0" if slug == "index" else ("0.9" if slug in ("species", "glossary", "faq", "cite", "taxonomy") else "0.8")
    urls.append("  <url><loc>%s</loc><lastmod>%s</lastmod><changefreq>monthly</changefreq><priority>%s</priority></url>" % (u, UPDATED, pri))
w(os.path.join(ROOT, "sitemap.xml"),
  '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
  + "\n".join(urls) + "\n</urlset>\n")

w(os.path.join(ROOT, "robots.txt"),
  "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % DOMAIN)

w(os.path.join(ROOT, "site.webmanifest"), json.dumps({
    "name": "昆虫蚂蚁 · 公益科普",
    "short_name": "昆虫蚂蚁", "description": SITE["description"], "lang": "zh-CN",
    "start_url": "index.html", "scope": "./", "display": "standalone",
    "background_color": "#faf6ed", "theme_color": "#b85c15",
    "icons": [{"src": "assets/img/logo.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any maskable"}],
    "categories": ["education", "science", "reference"]
}, ensure_ascii=False, indent=2) + "\n")

cff = """cff-version: 1.2.0
message: "如果引用了本站的内容或数据，请按此文件给出的信息标注来源。"
title: "昆虫蚂蚁：公益科普站点与离线数据集"
abstract: "原创、离线、可自由署名引用的中文蚂蚁科普站点，含 15 个内容页、术语表、常见类群图鉴、误解辨析与结构化数据集。"
type: dataset
authors:
  - name: "昆虫蚂蚁"
    website: "https://antplanet.com"
version: "%s"
date-released: "%s"
url: "https://antplanet.com"
repository-artifact: "https://antplanet.com/data/antplanet.com-dataset.json"
license: CC-BY-4.0
license-url: "https://antplanet.com/cite.html#license"
keywords:
  - 蚂蚁
  - 蚁科
  - 昆虫科普
  - 真社会性
  - 离线数据集
  - 开放科普
contact:
  - name: "“昆虫蚂蚁”（公开渠道见关于页）"
    website: "https://antplanet.com/about.html#contact"
preferred-citation:
  type: generic
  title: "昆虫蚂蚁 离线科普数据集"
  authors:
    - name: "昆虫蚂蚁"
  year: %s
  url: "https://antplanet.com/data/antplanet.com-dataset.json"
  notes: "版本 v%s，数据集采用 CC0 1.0；正文与插图采用 CC BY 4.0。"
""" % (VERSION, UPDATED, UPDATED[:4], VERSION)
w(os.path.join(ROOT, "CITATION.cff"), cff)

# 404
notfound = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>页面未找到 · 昆虫蚂蚁</title>
<meta name="color-scheme" content="light dark">
<meta http-equiv="Content-Security-Policy" content="%s"><link rel="icon" href="assets/img/favicon.svg">
<link rel="stylesheet" href="assets/css/site.css"></head><body><div class="wrap nf-wrap">
<img src="assets/img/logo.svg" alt="" class="nf-logo">
<h1 class="nf-title">这条路线没有信息素</h1><p class="lead nf-lead">页面不存在或已移动。你可以从首页重新出发，
或从下方的站点地图查找需要的条目。</p>
<div class="hero-cta nf-cta"><a class="btn" href="index.html">回到首页</a>
<a class="btn ghost" href="sitemap.xml">站点地图</a></div></div></body></html>""" % CSP
w(os.path.join(ROOT, "404.html"), notfound)

# Service Worker（仅同源、仅静态资源；file:// 下自动不注册）
cache_list = ["index.html", "404.html", "assets/css/site.css", "assets/js/data.js", "assets/js/site.js",
              "assets/img/logo.svg", "assets/img/favicon.svg", "site.webmanifest"]
cache_list += [s + ".html" for s in ORDER if s != "index"]
cache_list += ["assets/img/" + f for f in SVG_FILES if f not in ("logo.svg", "favicon.svg")]
cache_list.append("assets/img/og-cover.png")
sw = """/* 昆虫蚂蚁 Service Worker：首次访问后整站离线可用。
   仅缓存同源静态资源，不请求任何第三方地址。 */
var CACHE = 'antplanet.com-v%s';
var ASSETS = %s;
self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(ASSETS); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  e.respondWith(caches.match(req).then(function (hit) {
    var net = fetch(req).then(function (res) {
      if (res && res.status === 200 && res.type === 'basic') {
        var copy = res.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); });
      }
      return res;
    }).catch(function () { return hit; });
    return hit || net;
  }));
});
""" % (VERSION.replace(".", "-"), json.dumps(cache_list, ensure_ascii=False))
w(os.path.join(ROOT, "sw.js"), sw)

w(os.path.join(ROOT, "SHA256SUMS.txt"),
  "# 昆虫蚂蚁 文件校验和（SHA-256）\n# 版本 v%s · %s\n# 覆盖全部数据文件与静态资源；用于核对引用所依据的具体版本。\n" % (VERSION, UPDATED)
  + "".join("%s  %s\n" % (h, p) for p, h in SHA_ROWS))

# ===========================================================================
# 9. 回测元数据（供 check.py 使用）
# ===========================================================================
print("[7/7] 写出构建清单 …")
manifest = {
    "version": VERSION, "updated": UPDATED, "pages": ORDER,
    "anchors": {k: sorted(v) for k, v in ANCHORS.items()},
    "sections": [{"page": a, "id": b, "title": c} for a, b, c, _ in SECTION_INDEX],
    "search_count": len(SEARCH),
    "svg": SVG_FILES,
    "data_files": ["data/antplanet.com-dataset.json"] + ["data/" + x[0] for x in CSV_SPEC],
    "csv": [x[0] for x in CSV_SPEC],
    "sha": SHA_MAP,
    "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
}
w(os.path.join(ROOT, "tools", "build-manifest.json"), json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")

print("\n完成。页面 %d 个 · 术语 %d 条 · 类群 %d 个 · FAQ %d 条 · SVG %d 张 · 搜索索引 %d 条"
      % (len(ORDER), len(CD.GLOSSARY), len(CD.SPECIES), len(CD.FAQ), len(SVG_FILES), len(SEARCH)))
print("输出目录：%s" % ROOT)
