# -*- coding: utf-8 -*-
"""昆虫蚂蚁 原创矢量插图生成。

所有图形均由本站用 SVG 代码从零绘制，为教学用概括示意，不描摹、不复制
任何出版物、图库或第三方图片。采用与站点一致的 CC BY 4.0 许可。
配色与页面 CSS 变量保持同源，字体只使用系统字体栈。
"""

PALETTE = {
    "ink": "#2b2118",
    "muted": "#7a6a55",
    "amber": "#c2681c",
    "amber_l": "#e8a13c",
    "amber_pale": "#f7e6c8",
    "green": "#5b7a2f",
    "green_pale": "#e6ecd6",
    "line": "#d9cdb4",
    "paper": "#fffdf8",
    "bg": "#faf6ed",
    "blue": "#3c6b78",
    "blue_pale": "#dfeaec",
    "red": "#a9442e",
}

FONT = "-apple-system,BlinkMacSystemFont,Segoe UI,PingFang SC,Hiragino Sans GB,Microsoft YaHei,Noto Sans CJK SC,sans-serif"


def _svg(w, h, body, title, desc, extra=""):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d" font-family="{FONT}" {extra}>
<title id="t">{title}</title><desc id="d">{desc}</desc>
{body}
</svg>'''


def _label(x, y, text, size=15, color=None, anchor="start", weight="400", opacity=1):
    c = color or PALETTE["ink"]
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" '
            f'text-anchor="{anchor}" font-weight="{weight}" opacity="{opacity}">{text}</text>')


def _tspan_lines(x, y, lines, size=14, lh=22, color=None, anchor="start"):
    c = color or PALETTE["muted"]
    out = [f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{anchor}">']
    for i, ln in enumerate(lines):
        out.append(f'<tspan x="{x}" dy="{0 if i == 0 else lh}">{ln}</tspan>')
    out.append('</text>')
    return "".join(out)


# ---------------------------------------------------------------------------
# 站点标识：三节体段 + 膝状触角的抽象蚂蚁
# ---------------------------------------------------------------------------
def logo_svg():
    p = PALETTE
    body = f'''
<rect width="200" height="200" rx="44" fill="{p['amber']}"/>
<g fill="{p['paper']}">
  <circle cx="100" cy="62" r="23"/>
  <ellipse cx="100" cy="108" rx="20" ry="17"/>
  <ellipse cx="100" cy="157" rx="30" ry="26"/>
</g>
<g stroke="{p['paper']}" stroke-width="7" stroke-linecap="round" fill="none">
  <path d="M86 48 Q64 28 58 18"/><path d="M58 18 L44 12"/>
  <path d="M114 48 Q136 28 142 18"/><path d="M142 18 L156 12"/>
</g>
<g stroke="{p['paper']}" stroke-width="7" stroke-linecap="round" fill="none">
  <path d="M80 100 Q50 92 40 74"/><path d="M80 112 Q48 116 38 132"/><path d="M80 120 Q54 138 52 154"/>
  <path d="M120 100 Q150 92 160 74"/><path d="M120 112 Q152 116 162 132"/><path d="M120 120 Q146 138 148 154"/>
</g>
<circle cx="90" cy="58" r="4" fill="{p['amber']}"/><circle cx="110" cy="58" r="4" fill="{p['amber']}"/>
'''
    return _svg(200, 200, body, "昆虫蚂蚁标识", "抽象化的蚂蚁图形：三节体段、膝状触角与三对足，站点原创标识")


def favicon_svg():
    p = PALETTE
    body = f'''
<rect width="64" height="64" rx="14" fill="{p['amber']}"/>
<g fill="{p['paper']}"><circle cx="32" cy="20" r="8"/><ellipse cx="32" cy="34" rx="7" ry="6"/><ellipse cx="32" cy="50" rx="10" ry="9"/></g>
<g stroke="{p['paper']}" stroke-width="2.6" stroke-linecap="round" fill="none">
<path d="M27 15 Q20 9 18 6"/><path d="M37 15 Q44 9 46 6"/>
<path d="M25 32 Q16 30 13 25"/><path d="M25 36 Q15 38 13 43"/><path d="M39 32 Q48 30 51 25"/><path d="M39 36 Q49 38 51 43"/>
</g>'''
    return _svg(64, 64, body, "昆虫蚂蚁图标", "站点 favicon，抽象蚂蚁图形")


def og_cover_svg():
    p = PALETTE
    body = f'''
<rect width="1200" height="630" fill="{p['bg']}"/>
<rect x="0" y="0" width="1200" height="630" fill="none" stroke="{p['line']}" stroke-width="2"/>
<circle cx="1010" cy="150" r="220" fill="{p['amber_pale']}" opacity="0.65"/>
<circle cx="150" cy="560" r="170" fill="{p['green_pale']}" opacity="0.7"/>
{_label(80, 150, "昆虫蚂蚁", 48, p['amber'], weight="700")}
{_label(80, 250, "一座关于蚂蚁的", 62, p['ink'], weight="700")}
{_label(80, 330, "公益科普小站", 62, p['ink'], weight="700")}
{_tspan_lines(80, 400, ["分类与演化 · 身体结构 · 社会品级 · 生活史", "行为通讯 · 巢穴建筑 · 生态关系 · 常见类群 · 术语表"], 24, 38, p['muted'])}
<rect x="80" y="500" width="330" height="62" rx="31" fill="{p['amber']}"/>
{_label(245, 541, "原创 · 离线 · 自由引用", 24, p['paper'], anchor="middle", weight="600")}
<g transform="translate(830,330) scale(1.5)">
  <g fill="{p['ink']}" opacity="0.86"><ellipse cx="0" cy="-70" rx="34" ry="30"/><ellipse cx="0" cy="-22" rx="24" ry="19"/><ellipse cx="0" cy="42" rx="46" ry="40"/></g>
  <g stroke="{p['ink']}" stroke-width="6" stroke-linecap="round" fill="none" opacity="0.86">
    <path d="M-20 -88 Q-52 -118 -60 -136"/><path d="M-60 -136 L-78 -146"/>
    <path d="M20 -88 Q52 -118 60 -136"/><path d="M60 -136 L78 -146"/>
    <path d="M-22 -26 Q-66 -36 -82 -58"/><path d="M-22 -16 Q-70 -10 -86 6"/><path d="M-22 -6 Q-60 14 -62 34"/>
    <path d="M22 -26 Q66 -36 82 -58"/><path d="M22 -16 Q70 -10 86 6"/><path d="M22 -6 Q60 14 62 34"/>
  </g>
  <circle cx="-14" cy="-74" r="5" fill="{p['bg']}"/><circle cx="14" cy="-74" r="5" fill="{p['bg']}"/>
</g>
{_label(1120, 590, "antplanet.com", 22, p['muted'], anchor="end")}
'''
    return _svg(1200, 630, body, "昆虫蚂蚁 社交分享封面", "站点原创分享封面：标题、栏目概览与抽象蚂蚁图形")


# ---------------------------------------------------------------------------
# 图 1 蚂蚁身体结构（侧视，带引线标注）
# ---------------------------------------------------------------------------
def anatomy_svg():
    p = PALETTE
    body = [f'<rect width="960" height="560" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="558" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 40, "工蚁侧视结构 · 概括示意", 20, p['ink'], weight="700"),
            _label(30, 66, "形态经教学化概括，不对应任何特定物种，不可用于种类鉴定", 13, p['muted'])]

    # 地面参考线
    body.append(f'<line x1="60" y1="470" x2="900" y2="470" stroke="{p["line"]}" stroke-width="2" stroke-dasharray="6 6"/>')

    # 六条足（先画，置于体下）
    legs = [
        "M340 300 Q270 300 236 350 Q220 380 214 452",
        "M356 312 Q286 330 268 386 Q260 420 262 462",
        "M372 320 Q320 350 320 404 Q320 438 322 466",
        "M430 320 Q470 344 480 396 Q486 432 486 466",
        "M446 310 Q510 322 536 372 Q552 412 556 462",
        "M460 298 Q536 290 574 336 Q596 376 602 452",
    ]
    for d in legs:
        body.append(f'<path d="{d}" stroke="{p["ink"]}" stroke-width="7" fill="none" stroke-linecap="round" opacity="0.82"/>')

    # 体段：头 / 中躯 / 腹柄 / 柄后腹
    body.append(f'<ellipse cx="300" cy="250" rx="62" ry="55" fill="{p["amber"]}" stroke="{p["ink"]}" stroke-width="3"/>')
    body.append(f'<ellipse cx="400" cy="278" rx="60" ry="46" fill="{p["amber_l"]}" stroke="{p["ink"]}" stroke-width="3"/>')
    body.append(f'<path d="M452 268 Q472 258 480 274 Q472 292 452 286 Z" fill="{p["ink"]}"/>')
    body.append(f'<ellipse cx="590" cy="290" rx="106" ry="82" fill="{p["amber_pale"]}" stroke="{p["ink"]}" stroke-width="3"/>')
    # 柄后腹分节
    for x in (546, 578, 610, 642):
        body.append(f'<path d="M{x} 220 Q{x+8} 290 {x} 360" stroke="{p["amber"]}" stroke-width="2" fill="none" opacity="0.55"/>')
    # 柄后腹末端防御结构
    body.append(f'<path d="M694 288 l22 -7 l-22 -7" fill="{p["red"]}" stroke="{p["red"]}" stroke-width="2"/>')

    # 复眼、单眼
    body.append(f'<ellipse cx="272" cy="232" rx="13" ry="16" fill="{p["ink"]}"/>')
    body.append(f'<circle cx="292" cy="212" r="4" fill="{p["ink"]}"/><circle cx="306" cy="218" r="4" fill="{p["ink"]}"/>')
    # 上颚
    body.append(f'<path d="M248 282 Q224 300 232 318 Q244 306 258 300" fill="{p["ink"]}"/>')
    body.append(f'<path d="M248 258 Q222 248 226 232 Q242 244 258 252" fill="{p["ink"]}"/>')
    # 膝状触角
    body.append(f'<path d="M262 208 Q232 172 208 168" stroke="{p["ink"]}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    body.append(f'<path d="M208 168 Q176 160 158 132" stroke="{p["ink"]}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    body.append(f'<path d="M262 220 Q236 196 220 200" stroke="{p["ink"]}" stroke-width="6" fill="none" stroke-linecap="round"/>')
    body.append(f'<path d="M220 200 Q194 198 180 178" stroke="{p["ink"]}" stroke-width="6" fill="none" stroke-linecap="round"/>')

    # 标注引线
    def callout(x1, y1, x2, y2, tx, ty, text, anchor="start"):
        return (f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{p["amber"]}" stroke-width="1.6" fill="none"/>'
                f'<circle cx="{x1}" cy="{y1}" r="3.5" fill="{p["amber"]}"/>'
                + _label(tx, ty, text, 15, p['ink'], anchor=anchor, weight="600"))

    body += [
        callout(272, 232, 150, 108, 60, 100, "复眼 / 单眼"),
        callout(208, 168, 108, 148, 40, 140, "膝状触角"),
        callout(238, 300, 150, 400, 60, 420, "上颚"),
        callout(300, 196, 300, 118, 300, 110, "头部", "middle"),
        callout(400, 232, 420, 128, 420, 120, "中躯（胸 + 并胸腹节）", "middle"),
        callout(466, 274, 470, 200, 470, 192, "腹柄 · 细腰", "middle"),
        callout(590, 208, 640, 128, 640, 120, "柄后腹（分节可见）", "middle"),
        callout(700, 288, 780, 232, 786, 228, "螫针 / 酸腺"),
        callout(320, 400, 250, 500, 60, 520, "三对足 · 前足具净角器"),
        callout(590, 372, 690, 420, 700, 440, "体表蜡层：承载识别信号"),
    ]
    body.append(_label(930, 540, "本站自绘", 12, p['muted'], anchor="end"))
    return _svg(960, 560, "".join(body), "蚂蚁身体结构示意",
                "工蚁侧视图，标注头部、上颚、膝状触角、复眼单眼、中躯、三对足、腹柄、柄后腹与末端防御结构")


# ---------------------------------------------------------------------------
# 蚂蚁 vs 白蚁
# ---------------------------------------------------------------------------
def compare_svg():
    p = PALETTE
    body = [f'<rect width="960" height="520" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="518" rx="10" fill="none" stroke="{p["line"]}"/>',
            f'<rect x="30" y="26" width="430" height="200" rx="12" fill="{p["amber_pale"]}"/>',
            f'<rect x="500" y="26" width="430" height="200" rx="12" fill="{p["blue_pale"]}"/>',
            _label(245, 62, "蚂蚁 · 膜翅目 蚁科", 21, p['ink'], "middle", "700"),
            _label(715, 62, "白蚁 · 蜚蠊目 等翅类", 21, p['ink'], "middle", "700")]

    def ant(cx, cy, s=1.0, color=None):
        c = color or p['ink']
        g = [f'<g transform="translate({cx},{cy}) scale({s})">']
        g.append(f'<g fill="{c}" opacity="0.85"><ellipse cx="-58" cy="0" rx="26" ry="24"/><ellipse cx="-12" cy="6" rx="20" ry="16"/><ellipse cx="52" cy="12" rx="38" ry="30"/></g>')
        g.append(f'<path d="M-26 2 Q-20 -6 -14 2 Q-20 10 -26 2" fill="{p["paper"]}"/>')
        g.append(f'<g stroke="{c}" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.85"><path d="M-72 -18 Q-92 -46 -100 -56"/><path d="M-100 -56 L-116 -62"/><path d="M-24 2 Q-56 -6 -70 -24"/><path d="M-18 12 Q-50 20 -60 40"/><path d="M0 12 Q20 22 26 42"/></g>')
        g.append('</g>')
        return "".join(g)

    def termite(cx, cy, s=1.0, color=None):
        c = color or p['blue']
        g = [f'<g transform="translate({cx},{cy}) scale({s})">']
        g.append(f'<g fill="{c}" opacity="0.8"><ellipse cx="-52" cy="0" rx="24" ry="22"/><rect x="-34" y="-18" width="40" height="36" rx="12"/><ellipse cx="52" cy="0" rx="52" ry="26"/></g>')
        g.append(f'<g stroke="{c}" stroke-width="4" fill="none" stroke-linecap="round"><path d="M-70 -10 Q-88 -26 -96 -30"/><path d="M-70 6 Q-88 16 -96 20"/><path d="M-28 16 Q-52 34 -58 46"/><path d="M-6 16 Q-14 36 -16 48"/><path d="M20 16 Q26 36 28 48"/></g>')
        g.append('</g>')
        return "".join(g)

    body.append(ant(245, 160, 1.15))
    body.append(termite(715, 160, 1.15))

    rows = [
        ("触角", "膝状弯折", "直、念珠状"),
        ("腰身", "明显细腰（腹柄 1–2 节）", "粗腰，胸腹不收窄"),
        ("有翅个体", "前翅明显大于后翅", "前后翅近等长、远长于体"),
        ("发育", "完全变态，有蛹期", "不完全变态，无蛹期"),
    ]
    y0 = 262
    for i, (a, b, c) in enumerate(rows):
        y = y0 + i * 58
        body.append(f'<rect x="30" y="{y}" width="900" height="50" rx="8" fill="{p["bg"] if i % 2 == 0 else p["paper"]}"/>')
        body.append(_label(50, y + 32, a, 16, p['muted'], weight="700"))
        body.append(_label(245, y + 32, b, 16, p['ink'], "middle", "600"))
        body.append(_label(715, y + 32, c, 16, p['ink'], "middle", "600"))
    body.append(_label(930, 510, "本站自绘 · 概括示意", 12, p['muted'], anchor="end"))
    return _svg(960, 520, "".join(body), "蚂蚁与白蚁四点对比",
                "对比蚂蚁与白蚁在触角形状、腰身、翅与发育方式上的差异")


# ---------------------------------------------------------------------------
# 品级形态对比
# ---------------------------------------------------------------------------
def caste_svg():
    p = PALETTE
    body = [f'<rect width="960" height="420" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="418" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "四种常见品级 · 概括性形态对比", 20, p['ink'], weight="700"),
            _label(30, 62, "比例经教学化处理；品级是否出现、形态差异大小因类群而异", 13, p['muted'])]

    items = [
        ("蚁后 Queen", "体大 · 腹部可随产卵膨大", "曾着生飞行肌，交配后脱翅", 1.15, p['amber']),
        ("工蚁 Worker", "无翅 · 体型最常规", "觅食、育幼、筑巢、清理", 0.9, p['amber_l']),
        ("兵蚁 Soldier", "头部与上颚比例显著加大", "防御、切割、搬运重物", 1.0, p['amber']),
        ("雄蚁 Male", "有翅 · 复眼较发达", "婚飞交配，不参与巢内劳作", 0.85, p['blue']),
    ]
    for i, (t, d1, d2, s, col) in enumerate(items):
        x = 140 + i * 230
        body.append(f'<rect x="{x-105}" y="84" width="210" height="290" rx="12" fill="{p["bg"]}" stroke="{p["line"]}"/>')
        cy = 190
        g = [f'<g transform="translate({x},{cy}) scale({s})">']
        head_r = 34 if i == 2 else 26
        g.append(f'<g fill="{col}" stroke="{p["ink"]}" stroke-width="2.4"><ellipse cx="-42" cy="-6" rx="{head_r}" ry="{head_r*0.85}"/><ellipse cx="6" cy="0" rx="21" ry="17"/><ellipse cx="66" cy="6" rx="{44 if i == 0 else 36}" ry="{34 if i == 0 else 28}"/></g>')
        g.append(f'<path d="M-16 -2 Q-10 -10 -4 -2 Q-10 6 -16 -2" fill="{p["paper"]}" stroke="{p["ink"]}" stroke-width="1.6"/>')
        if i == 2:
            g.append(f'<path d="M-68 -18 Q-88 -30 -92 -12 Q-80 -2 -66 -6" fill="{p["ink"]}"/>')
        if i == 3:
            g.append(f'<g fill="{p["blue_pale"]}" stroke="{p["blue"]}" stroke-width="2" opacity="0.9"><ellipse cx="6" cy="-30" rx="40" ry="12" transform="rotate(-22 6 -30)"/><ellipse cx="14" cy="-40" rx="34" ry="10" transform="rotate(-14 14 -40)"/></g>')
        g.append(f'<g stroke="{p["ink"]}" stroke-width="4.5" fill="none" stroke-linecap="round"><path d="M-56 -26 Q-78 -52 -84 -60"/><path d="M-84 -60 L-96 -66"/><path d="M-6 4 Q-38 0 -50 -16"/><path d="M-2 12 Q-32 22 -40 40"/><path d="M16 12 Q40 22 46 40"/></g>')
        g.append('</g>')
        body.append("".join(g))
        body.append(_label(x, 300, t, 17, p['ink'], "middle", "700"))
        body.append(_label(x, 326, d1, 13, p['muted'], "middle"))
        body.append(_label(x, 348, d2, 13, p['muted'], "middle"))
    body.append(_label(930, 402, "本站自绘", 12, p['muted'], anchor="end"))
    return _svg(960, 420, "".join(body), "蚂蚁四种品级形态对比",
                "蚁后、工蚁、兵蚁、雄蚁四种常见品级的概括性外形差异")


# ---------------------------------------------------------------------------
# 社会结构
# ---------------------------------------------------------------------------
def social_svg():
    p = PALETTE
    body = [f'<rect width="960" height="480" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="478" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "真社会性的三条判据 · 与蚁群品级关系", 20, p['ink'], weight="700")]
    # 中心
    body.append(f'<circle cx="480" cy="250" r="86" fill="{p["amber"]}" opacity="0.92"/>')
    body.append(_label(480, 244, "蚁 群", 30, p['paper'], "middle", "700"))
    body.append(_label(480, 272, "Colony", 15, p['paper'], "middle"))
    nodes = [
        (150, 130, "蚁后", "生殖", p['amber_l']),
        (810, 130, "工蚁", "劳作 / 育幼", p['green_pale']),
        (150, 370, "兵蚁", "防御 / 切割", p['amber_pale']),
        (810, 370, "雄蚁", "婚飞交配", p['blue_pale']),
        (480, 105, "卵 · 幼虫 · 蛹", "被合作照料", p['bg']),
        (480, 400, "巢体与信息素网络", "留痕协调", p['bg']),
    ]
    for x, y, t, d, col in nodes:
        body.append(f'<line x1="480" y1="250" x2="{x}" y2="{y}" stroke="{p["line"]}" stroke-width="2"/>')
        body.append(f'<rect x="{x-100}" y="{y-34}" width="200" height="68" rx="10" fill="{col}" stroke="{p["line"]}"/>')
        body.append(_label(x, y - 4, t, 17, p['ink'], "middle", "700"))
        body.append(_label(x, y + 18, d, 13, p['muted'], "middle"))
    # 三条判据
    for i, t in enumerate(["① 合作育幼", "② 世代重叠", "③ 生殖分工"]):
        x = 200 + i * 280
        body.append(f'<rect x="{x-95}" y="440" width="190" height="30" rx="15" fill="{p["green_pale"]}"/>')
        body.append(_label(x, 460, t, 14, p['green'], "middle", "700"))
    return _svg(960, 480, "".join(body), "蚁群社会结构示意",
                "以蚁群为中心连接蚁后、工蚁、兵蚁、雄蚁、幼体与巢体网络，并列出真社会性三条判据")


# ---------------------------------------------------------------------------
# 生活史循环
# ---------------------------------------------------------------------------
def lifecycle_svg():
    p = PALETTE
    body = [f'<rect width="960" height="500" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="498" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "个体发育内圈 × 群落建立外圈", 20, p['ink'], weight="700"),
            _label(30, 62, "完全变态四阶段与婚飞—建群流程的概括关系，非等比例", 13, p['muted'])]
    cx, cy = 480, 268
    body.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="{p["line"]}" stroke-width="2" stroke-dasharray="5 6"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="222" fill="none" stroke="{p["green_pale"]}" stroke-width="2"/>')
    stages = [
        (cx, cy - 150, "卵", "极小 · 常难以单粒分辨", p['amber_pale']),
        (cx + 150, cy, "幼虫", "无足蛆状 · 全依赖工蚁喂食", p['amber_pale']),
        (cx, cy + 150, "蛹", "裸蛹或茧 · 常被误称蚁卵", p['amber_pale']),
        (cx - 150, cy, "成虫", "体壁硬化后承担巢内任务", p['amber_pale']),
    ]
    for x, y, t, d, col in stages:
        body.append(f'<circle cx="{x}" cy="{y}" r="54" fill="{col}" stroke="{p["amber"]}" stroke-width="2.5"/>')
        body.append(_label(x, y + 4, t, 20, p['ink'], "middle", "700"))
        body.append(_label(x, y + 76, d, 12, p['muted'], "middle"))
    # 内圈箭头
    for a in range(4):
        import math
        ang = math.radians(-90 + a * 90 + 45)
        x1, y1 = cx + 118 * math.cos(ang), cy + 118 * math.sin(ang)
        body.append(f'<circle cx="{x1:.0f}" cy="{y1:.0f}" r="10" fill="{p["amber"]}"/>')
        body.append(f'<path d="M{x1-4:.0f} {y1:.0f} l8 0 m-4 -4 l4 4 l-4 4" stroke="{p["paper"]}" stroke-width="2" fill="none"/>')
    # 外圈流程
    outer = [
        (cx, cy - 222, "婚飞", "有翅繁殖蚁同步离巢交配"),
        (cx + 222, cy, "脱翅建巢", "受精囊储精 · 闭巢育第一批工蚁"),
        (cx, cy + 222, "群落成长", "工蚁接手觅食，进入正反馈"),
        (cx - 222, cy, "成熟与繁殖", "产出新一批有翅繁殖蚁"),
    ]
    for x, y, t, d in outer:
        body.append(f'<rect x="{x-92}" y="{y-26}" width="184" height="52" rx="10" fill="{p["green_pale"]}" stroke="{p["green"]}" stroke-width="1.5"/>')
        body.append(_label(x, y - 3, t, 15, p['green'], "middle", "700"))
        body.append(_label(x, y + 16, d, 11, p['ink'], "middle"))
    body.append(_label(930, 486, "本站自绘", 12, p['muted'], anchor="end"))
    return _svg(960, 500, "".join(body), "蚂蚁生活史循环",
                "内圈为卵幼虫蛹成虫完全变态四阶段，外圈为婚飞、脱翅建巢、群落成长与成熟繁殖")


# ---------------------------------------------------------------------------
# 信息素踪迹
# ---------------------------------------------------------------------------
def trail_svg():
    p = PALETTE
    body = [f'<rect width="960" height="420" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="418" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "踪迹信息素：正反馈让路线被\"投票\"出来", 20, p['ink'], weight="700"),
            _label(30, 62, "食物耗尽后不再补充标记，旧路线随挥发自然消退（概念图）", 13, p['muted'])]
    # 巢
    body.append(f'<ellipse cx="130" cy="240" rx="66" ry="54" fill="{p["amber_pale"]}" stroke="{p["amber"]}" stroke-width="2.5"/>')
    body.append(_label(130, 246, "蚁 巢", 20, p['ink'], "middle", "700"))
    body.append(_label(130, 316, "工蚁由此出发", 13, p['muted'], "middle"))
    # 食源
    body.append(f'<circle cx="820" cy="240" r="60" fill="{p["green_pale"]}" stroke="{p["green"]}" stroke-width="2.5"/>')
    body.append(_label(820, 238, "食 源", 20, p['green'], "middle", "700"))
    body.append(_label(820, 264, "持续可得", 13, p['muted'], "middle"))
    # 主路径（粗、密集点）
    body.append(f'<path d="M196 240 Q480 190 760 240" stroke="{p["amber"]}" stroke-width="16" fill="none" stroke-linecap="round" opacity="0.18"/>')
    import math
    for i in range(22):
        t = i / 21
        x = 210 + t * 590
        y = 240 - 50 * math.sin(math.pi * t)
        body.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{5 + 2*math.sin(math.pi*t):.1f}" fill="{p["amber"]}" opacity="0.75"/>')
    # 消退的旧分支
    body.append(f'<path d="M420 205 Q520 110 640 130" stroke="{p["muted"]}" stroke-width="2" fill="none" stroke-dasharray="5 8"/>')
    for i in range(6):
        t = i / 5
        x = 440 + t * 180
        y = 190 - 60 * math.sin(math.pi * t)
        body.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="3.5" fill="{p["muted"]}" opacity="{0.55 - 0.08*i:.2f}"/>')
    body.append(_label(640, 112, "旧分支 · 标记衰减", 13, p['muted'], "middle"))
    # 工蚁小图形
    for x, y, rot in [(300, 226, 0), (500, 202, 0), (690, 224, 0)]:
        body.append(f'<g transform="translate({x},{y}) rotate({rot})"><ellipse cx="-7" cy="0" rx="5" ry="4" fill="{p["ink"]}"/><ellipse cx="2" cy="0" rx="4" ry="3" fill="{p["ink"]}"/><ellipse cx="12" cy="0" rx="7" ry="5" fill="{p["ink"]}"/></g>')
    # 说明条
    body.append(f'<rect x="30" y="350" width="900" height="48" rx="10" fill="{p["bg"]}"/>')
    body.append(_label(50, 380, "① 侦察蚁发现食物　② 返巢沿路留痕　③ 同伴循迹并继续强化　④ 食源消失后标记挥发、群体转向", 15, p['ink']))
    return _svg(960, 420, "".join(body), "踪迹信息素路径示意",
                "蚁巢与食源之间由信息素标记形成强化路径，旧分支随标记挥发而消退")


# ---------------------------------------------------------------------------
# 蚁巢剖面
# ---------------------------------------------------------------------------
def nest_svg():
    p = PALETTE
    body = [f'<rect width="960" height="600" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="598" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "概括性地下巢系剖面 · 功能分区与被动式调温", 20, p['ink'], weight="700"),
            _label(30, 62, "不对应任何特定物种的真实尺度；请勿据此挖掘或破坏巢体", 13, p['muted'])]
    # 土层
    body.append(f'<rect x="30" y="96" width="900" height="474" fill="{p["amber_pale"]}" opacity="0.45"/>')
    for i in range(5):
        y = 150 + i * 88
        body.append(f'<line x1="30" y1="{y}" x2="930" y2="{y}" stroke="{p["amber"]}" stroke-width="1" opacity="0.18" stroke-dasharray="4 8"/>')
    # 地表与蚁丘
    body.append(f'<path d="M30 96 Q400 96 460 96 Q480 62 520 62 Q560 62 580 96 Q700 96 930 96" fill="{p["green_pale"]}" stroke="{p["green"]}" stroke-width="2.5"/>')
    body.append(f'<path d="M436 96 Q470 46 520 46 Q570 46 604 96 Z" fill="{p["amber_l"]}" stroke="{p["amber"]}" stroke-width="2"/>')
    body.append(_label(520, 36, "蚁丘 · 集热与通风", 14, p['ink'], "middle", "700"))
    # 主通道
    body.append(f'<path d="M520 96 L520 520" stroke="{p["bg"]}" stroke-width="30" fill="none" stroke-linecap="round"/>')
    body.append(f'<path d="M520 96 L520 520" stroke="{p["amber"]}" stroke-width="2" fill="none" stroke-dasharray="4 8" opacity="0.6"/>')
    # 腔室
    rooms = [
        (330, 170, "育幼室", "温湿度最稳定", p['amber_l']),
        (710, 170, "储粮室", "干燥 · 防霉", p['green_pale']),
        (300, 280, "育幼室", "幼体分层搬运", p['amber_l']),
        (720, 280, "垃圾区", "残骸与尸体集中", p['blue_pale']),
        (330, 390, "工蚁活动区", "交哺与整理", p['bg']),
        (710, 390, "蚁后室", "产卵与化学信号", p['amber_pale']),
        (520, 500, "深层越冬腔室", "温度波动最小", p['blue_pale']),
    ]
    for x, y, t, d, col in rooms:
        body.append(f'<path d="M520 {y if x==520 else y} L{x} {y}" stroke="{p["bg"]}" stroke-width="16" fill="none"/>')
        body.append(f'<rect x="{x-92}" y="{y-30}" width="184" height="60" rx="14" fill="{col}" stroke="{p["ink"]}" stroke-width="1.6"/>')
        body.append(_label(x, y - 4, t, 15, p['ink'], "middle", "700"))
        body.append(_label(x, y + 17, d, 12, p['muted'], "middle"))
    # 温湿度标注
    body.append(f'<rect x="30" y="110" width="150" height="72" rx="10" fill="{p["paper"]}" stroke="{p["line"]}"/>')
    body.append(_label(45, 136, "浅层：温度波动大", 13, p['ink']))
    body.append(_label(45, 158, "随日照快速升温", 13, p['muted']))
    body.append(f'<rect x="30" y="486" width="150" height="72" rx="10" fill="{p["paper"]}" stroke="{p["line"]}"/>')
    body.append(_label(45, 512, "深层：温度稳定", 13, p['ink']))
    body.append(_label(45, 534, "低温期收拢越冬", 13, p['muted']))
    body.append(_label(930, 586, "本站自绘", 12, p['muted'], anchor="end"))
    return _svg(960, 600, "".join(body), "地下蚁巢剖面示意",
                "展示地表蚁丘、竖直主道、多层腔室、育幼室、储粮室、垃圾区、蚁后室与深层越冬腔室")


# ---------------------------------------------------------------------------
# 生态关系网
# ---------------------------------------------------------------------------
def ecology_svg():
    p = PALETTE
    body = [f'<rect width="960" height="500" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="498" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "以蚁群为中心的生态关系网", 20, p['ink'], weight="700"),
            _label(30, 62, "每条连线代表一类关系；概括示意，不代表强度或方向权重", 13, p['muted'])]
    cx, cy = 480, 270
    nodes = [
        (150, 130, "植物 / 蚁栖植物", "巢室 · 食物体 · 蚁播", p['green_pale']),
        (480, 108, "产蜜露昆虫", "蚜虫 · 介壳虫 · 蜜露", p['amber_pale']),
        (810, 130, "真菌", "切叶培菌 · 真菌园", p['green_pale']),
        (150, 270, "猎物与捕食者", "捕食 · 也被捕食", p['blue_pale']),
        (810, 270, "土壤", "翻动 · 通气 · 养分", p['amber_pale']),
        (150, 410, "种子", "油质体 · 搬运与遗弃", p['green_pale']),
        (480, 432, "蚁客与寄生者", "甲虫 · 螨 · 社会寄生", p['blue_pale']),
        (810, 410, "人类活动", "生防 · 室内 · 入侵", p['amber_pale']),
    ]
    for x, y, t, d, col in nodes:
        body.append(f'<line x1="{cx}" y1="{cy}" x2="{x}" y2="{y}" stroke="{p["line"]}" stroke-width="2"/>')
        body.append(f'<rect x="{x-105}" y="{y-32}" width="210" height="64" rx="10" fill="{col}" stroke="{p["line"]}"/>')
        body.append(_label(x, y - 3, t, 15, p['ink'], "middle", "700"))
        body.append(_label(x, y + 18, d, 12, p['muted'], "middle"))
    body.append(f'<circle cx="{cx}" cy="{cy}" r="76" fill="{p["amber"]}"/>')
    body.append(_label(cx, cy - 2, "蚁 群", 26, p['paper'], "middle", "700"))
    body.append(_label(cx, cy + 24, "Colony", 14, p['paper'], "middle"))
    return _svg(960, 500, "".join(body), "蚂蚁生态关系网",
                "以蚁群为中心连接植物、产蜜露昆虫、真菌、猎物与捕食者、土壤、种子、蚁客及人类活动")


# ---------------------------------------------------------------------------
# 演化时间轴
# ---------------------------------------------------------------------------
def timeline_svg():
    p = PALETTE
    body = [f'<rect width="960" height="420" fill="{p["paper"]}"/>',
            f'<rect x="1" y="1" width="958" height="418" rx="10" fill="none" stroke="{p["line"]}"/>',
            _label(30, 38, "演化与研究史 · 概括性时间轴", 20, p['ink'], weight="700"),
            _label(30, 62, "非等比例；年代为约数或世纪尺度，具体数值随研究更新", 13, p['muted'])]
    body.append(f'<line x1="60" y1="230" x2="910" y2="230" stroke="{p["amber"]}" stroke-width="5" stroke-linecap="round"/>')
    items = [
        (110, "约 1.13 亿年前", "早期蚂蚁化石", "白垩纪 · 兼具似蜂特征", "up"),
        (250, "白垩纪中晚期", "与被子植物共同辐射", "主要支系格局奠定", "down"),
        (390, "始新世", "琥珀中的社会快照", "工蚁品级与共生证据", "up"),
        (530, "渐新世以来", "培菌与蚁播共生", "协同演化加深", "down"),
        (670, "18–19 世纪", "分类学与自然史", "命名体系 · 社会性观察", "up"),
        (810, "20 世纪至今", "实验 → 分子 → 组学", "信息素 · 系统发育 · 公众科学", "down"),
    ]
    for x, era, t, d, side in items:
        body.append(f'<circle cx="{x}" cy="230" r="9" fill="{p["paper"]}" stroke="{p["amber"]}" stroke-width="3.5"/>')
        if side == "up":
            y = 120
            body.append(f'<line x1="{x}" y1="221" x2="{x}" y2="{y+62}" stroke="{p["line"]}" stroke-width="1.6"/>')
        else:
            y = 288
            body.append(f'<line x1="{x}" y1="239" x2="{x}" y2="{y}" stroke="{p["line"]}" stroke-width="1.6"/>')
        body.append(f'<rect x="{x-72}" y="{y}" width="144" height="62" rx="9" fill="{p["bg"]}" stroke="{p["line"]}"/>')
        body.append(_label(x, y + 22, era, 12, p['amber'], "middle", "700"))
        body.append(_label(x, y + 42, t, 13, p['ink'], "middle", "600"))
        body.append(_label(x, y + 58, d, 10, p['muted'], "middle"))
    body.append(f'<rect x="60" y="368" width="850" height="34" rx="8" fill="{p["green_pale"]}"/>')
    body.append(_label(485, 390, "化石记录 → 形态分类 → 实验行为学 → 理论建模 → 分子系统学 → 组学与公众科学", 13, p['green'], "middle", "600"))
    return _svg(960, 420, "".join(body), "蚂蚁演化与研究史时间轴",
                "从白垩纪早期蚂蚁化石到新生代共生关系、近代分类学与现代组学及公众科学的概括节点")


def og_cover_png(path):
    """生成 PNG 版社交分享封面（与 SVG 版同源设计，纯代码绘制）。

    使用系统自带 Noto CJK 字体，不加载任何外部字体资源；若无中文字体则
    自动退化为纯图形 + 拉丁字符，保证产物始终可生成。
    """
    from PIL import Image, ImageDraw, ImageFont

    p = PALETTE
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), p["bg"])
    d = ImageDraw.Draw(im)

    def font(size, bold=False):
        base = "/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc" % ("Bold" if bold else "Regular")
        for idx in (2, 0, 1, 3):
            try:
                return ImageFont.truetype(base, size, index=idx)
            except Exception:
                continue
        return ImageFont.load_default()

    # 背景装饰
    d.ellipse([790, -80, 1240, 370], fill="#f7e6c8")
    d.ellipse([-40, 430, 300, 770], fill="#e6ecd6")
    d.rectangle([1, 1, W - 2, H - 2], outline=p["line"], width=2)

    f_small = font(28, True)
    f_big = font(62, True)
    f_mid = font(24)
    f_btn = font(24, True)
    f_foot = font(22)
    d.text((80, 128), "昆虫蚂蚁", font=font(42, True), fill=p["amber"])
    d.text((80, 214), "一座关于蚂蚁的", font=f_big, fill=p["ink"])
    d.text((80, 296), "公益科普小站", font=f_big, fill=p["ink"])
    d.text((80, 388), "分类与演化 · 身体结构 · 社会品级 · 生活史", font=f_mid, fill=p["muted"])
    d.text((80, 424), "行为通讯 · 巢穴建筑 · 生态关系 · 常见类群 · 术语表", font=f_mid, fill=p["muted"])
    d.rounded_rectangle([80, 496, 410, 558], radius=31, fill=p["amber"])
    d.text((108, 508), "原创 · 离线 · 自由引用", font=f_btn, fill=p["paper"])
    d.text((1120, 584), "antplanet.com", font=f_foot, fill=p["muted"], anchor="ra")

    # 抽象蚂蚁（三节体段 + 膝状触角 + 三对足）
    cx, cy, s = 930, 350, 1.5
    def E(box, fill):
        d.ellipse([cx + box[0] * s, cy + box[1] * s, cx + box[2] * s, cy + box[3] * s], fill=fill)
    def L(pts, width=6):
        d.line([(cx + x * s, cy + y * s) for x, y in pts], fill=p["ink"], width=max(2, int(width * s)), joint="curve")
    E((-34, -100, 34, -40), p["ink"])
    E((-24, -41, 24, -3), p["ink"])
    E((-46, 2, 46, 82), p["ink"])
    L([(-20, -88), (-52, -118), (-60, -136)], 6)
    L([(-60, -136), (-78, -146)], 6)
    L([(20, -88), (52, -118), (60, -136)], 6)
    L([(60, -136), (78, -146)], 6)
    for pts in [
        [(-22, -26), (-66, -36), (-82, -58)],
        [(-22, -16), (-70, -10), (-86, 6)],
        [(-22, -6), (-60, 14), (-62, 34)],
        [(22, -26), (66, -36), (82, -58)],
        [(22, -16), (70, -10), (86, 6)],
        [(22, -6), (60, 14), (62, 34)],
    ]:
        L(pts, 6)
    E((-19, -79, -9, -69), p["bg"])
    E((9, -79, 19, -69), p["bg"])
    im.save(path, "PNG", optimize=True)
    return path


def all_art():
    return {
        "logo.svg": logo_svg(),
        "favicon.svg": favicon_svg(),
        "og-cover.svg": og_cover_svg(),
        "ant-anatomy.svg": anatomy_svg(),
        "compare-ant-termite.svg": compare_svg(),
        "caste-compare.svg": caste_svg(),
        "social-structure.svg": social_svg(),
        "lifecycle.svg": lifecycle_svg(),
        "pheromone-trail.svg": trail_svg(),
        "nest-section.svg": nest_svg(),
        "ecology-web.svg": ecology_svg(),
        "evolution-timeline.svg": timeline_svg(),
    }
