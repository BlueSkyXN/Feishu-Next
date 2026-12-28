"""Generate synthetic SVG/HTML examples without network, browser or Feishu calls."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from html import escape
from pathlib import Path
import sys

# 直接运行示例时，连 Python 的编译缓存也不写入技能目录。
if __name__ == "__main__":
    sys.dont_write_bytecode = True

from board_svg import Board, INK, SUB


def cards():
    b = Board(width=1040, margin=24)
    y = b.title("借书前后，哪些事可以在线办？")
    before = b.group(24, y, 992, "找书与取书", [
        dict(title="查哪家馆有书", body="输入书名或作者，按版本和分馆筛选。", footer="查看馆名、架位和可借状态"),
        dict(title="预约取书", body="选中要借的书，指定取书地点后提交申请。", footer="保存预约号，随时查进度"),
        dict(title="改取书地点", tag="发出前", body="从预约记录改选分馆。书已发出时请联系服务台。", footer="核对新的取书地点"),
    ], columns=3, tone="blue", size=21)
    after = b.group(24, before.bottom + 20, 992, "借阅与归还", [
        dict(title="查到期日", body="打开在借书单，按归还日期排序。", footer="查看每册书的到期日"),
        dict(title="续借一本书", tag="到期前", body="选中在借的书。有人排队预约时不能续借。", footer="查看新到期日或未通过原因"),
        dict(title="核对还书记录", body="对照还书凭条和账户中的归还记录。", footer="确认还书时间和收书分馆"),
    ], columns=3, tone="teal", size=21)
    b.band(24, after.bottom + 20, 992, "记录有误", "带上借阅证和相关凭条，到服务台核对。", tone="orange")
    return b


def swimlanes():
    b = Board()
    y = b.title("借阅记录有误，谁来更正？", "沿实线查交接，虚线是回告。", tone="blue")
    rows = [
        ("读者", "blue", "提交还书凭条", "写明书名、还书时间和分馆。", "核对更正结果", "收到通知，凭受理编号查记录。"),
        ("服务台", "purple", "受理并查找收书记录", "给出受理编号，按凭条查台账。", "交给馆员复核", "附上原始记录和不一致的字段。"),
        ("馆员", "teal", "核对借还明细", "确认入库时间和借阅人。", "更正并通知读者", "说明改了哪条记录、何时生效。"),
    ]
    pairs = []
    for role, tone, t1, body1, t2, body2 in rows:
        h = max(b.card_height(416, t1, body1, size=23), b.card_height(416, t2, body2, size=23))
        c = b.colors(tone)
        b.box(40, y, 112, h, fill=c.tint, stroke=c.edge)
        b.text(48, y + h / 2 - 15, 96, role, size=22, weight=700, color=c.ink, align="center")
        left = b.card(168, y, 416, t1, body1, tone=tone, height=h, size=23)
        right = b.card(652, y, 416, t2, body2, tone=tone, height=h, size=23)
        if pairs:  # 读者的第二张卡是回告终点，后两行才有同一角色内的顺序。
            b.connector([(left.right + 6, left.cy), (right.x - 6, left.cy)], tone=tone)
        pairs.append((left, right))
        y = right.bottom + 54
    reader, desk = pairs[0][0], pairs[1][0]
    b.connector([(reader.cx, reader.bottom + 4), (desk.cx, desk.y - 4)], tone="slate")
    b.chip(reader.cx + 16, reader.bottom + 10, "还书凭条", tone="slate", size=19)
    handoff, review = pairs[1][1], pairs[2][0]
    mid = handoff.bottom + 27
    b.connector([(handoff.cx, handoff.bottom + 4), (handoff.cx, mid),
                 (review.cx, mid), (review.cx, review.y - 4)], tone="slate")
    b.chip(510, mid - 17, "争议字段与原始记录", tone="slate", size=19)
    start, end = pairs[-1][1], pairs[0][1]
    b.connector([(start.right + 6, start.cy), (1122, start.cy), (1122, end.cy),
                 (end.right + 6, end.cy)], tone="orange", dashed=True)
    b.chip(1091, pairs[1][1].cy - 17, "回告", tone="orange", size=19)
    b.band(40, start.bottom + 24, 1120, "仍有疑问", "读者凭原受理编号补充凭证，服务台沿原记录继续核对。", tone="orange")
    return b


def comparison():
    # 把颜色留给建议行动。其余列仍可沿一行横向追查。
    b = Board(width=1040, margin=24, palette={"quiet": ("#E8EEFA", "#F6F8FD")})
    y = b.title("服务请求卡在哪一步？", "从问题向右读到复核方法。")
    rows = [
        ("接到请求后\n找不到负责人", "消息散在多个渠道，没有接手记录。", "登记类型和负责人。\n转交时写清谁接手。", "新收和转交的请求，\n都能查到负责人吗？"),
        ("同类请求\n次序不同", "谁先办取决于\n口头沟通。", "按影响和紧急程度排序，\n记下调整理由。", "同样的情况，采用的\n排序依据一致吗？"),
        ("进度已更新\n当事人还在等", "只改了记录，\n通知没跟上。", "更新时通知提交人，\n记录发出时间。", "从更新到发出通知，\n隔了多久？"),
    ]
    block = b.matrix(24, y, 992, ["遇到的问题", "现在的做法", "建议怎么改", "怎么核对"], rows,
                     row_tags=["登记", "排序", "通知"], weights=[22, 22, 29, 27],
                     tones=["quiet", "quiet", "blue", "quiet"], size=20, gap=8)
    b.band(24, block.bottom + 16, 992, "抽查方法",
           "挑两条同类请求，核对负责人和排序依据，再比对进度更新时间和通知发出时间。")
    return b


def guide():
    """用一整行示例对应四个输入项，提交后按通知结果分流。"""
    b = Board(width=1040, margin=24)
    blue = b.colors("blue")
    y = b.title("工作坊报名", "确认有席位再出发，候补时请等通知。")
    form = b.box(24, y, 992, 192, fill=blue.tint, radius=18)
    b.box(38, y + 124, 964, 54, fill="#FFFFFF", radius=10)
    fields = [
        ("选择场次", "核对日期和地点。\n同一时段只选一场。", "周六上午 · 木工入门"),
        ("填写人数", "每人占一个席位。\n陪同者也要登记。", "儿童 1 人，陪同 1 人"),
        ("核对名单", "按实际到场人员登记，\n核对姓名和人数。", "名单共 2 人"),
        ("填写联系方式", "选择常用的接收方式。\n改期也从这里通知。", "电子邮件"),
    ]
    for i, (label, rule, example) in enumerate(fields):
        x = 52 + i * 242
        b.text(x, y + 16, 222, f"{i + 1}   {label}", size=23, weight=700, color=blue.ink, max_lines=1)
        b.text(x, y + 58, 222, rule, size=20, max_lines=2)
        b.text(x, y + 138, 222, example, size=19, weight=600, color=blue.ink, max_lines=1)
    y = form.bottom + 24
    action = b.box(308, y, 424, 60, fill=blue.accent, radius=30)
    b.text(action.x, y + 13, action.width, "5   提交申请，查看报名结果", size=23,
           color=blue.on_accent, weight=700, align="center")
    y = action.bottom + 52
    b.box(action.cx - 1, action.bottom, 2, 26, fill=blue.accent, radius=0)
    for cx, tone in [(268, "teal"), (772, "orange")]:
        b.connector([(action.cx, y - 26), (cx, y - 26), (cx, y - 4)], tone=tone)
    confirmed = b.card(24, y, 488, "已确认，可以出发", "保留报名码。出发前再核对一次场次和地点。",
                       footer="临时不去，请取消报名，释放席位。", tone="teal", variant="solid", size=21)
    waiting = b.card(528, y, 488, "候补中，先等通知", "暂时没有席位。有空位时，按候补顺序通知。",
                     footer="只有收到确认通知后才能入场。", tone="orange", variant="solid", size=21)
    y = max(confirmed.bottom, waiting.bottom) + 20
    b.band(24, y, 992, "到场签到", "在入口扫码并核对人数。无法出示报名码时，请服务台核实报名信息。", tone="teal")
    return b


def architecture():
    """追踪一次查询。入口看书名，服务按版本匹配，数据按条码返回。"""
    b = Board(width=1080, margin=24)
    y = b.title("从书名查到可借的那一本", "实线为查询与返回，虚线为筛选条件。")
    blue, teal, purple = (b.colors(t) for t in ("blue", "teal", "purple"))
    # 筛选条件只约束检索服务，不和请求处理串成四步。
    top = b.box(282, y, 500, 62, fill=purple.tint)
    b.text(top.x + 16, top.y + 15, top.width - 32, "筛选条件    分馆、语言、版本、仅看可借", size=21,
           color=purple.ink, weight=600, align="center", max_lines=1)
    y = top.bottom + 40
    b.connector([(top.cx, top.bottom), (top.cx, y - 4)], tone="purple", dashed=True)
    core = b.box(282, y, 500, 338, fill=teal.tint, radius=18)
    b.box(core.x, y, core.width, 72, fill=teal.accent, radius=18)
    b.box(core.x, y + 51, core.width, 21, fill=teal.accent, radius=0)
    b.icon(core.x + 24, y + 18, "search", size=36, inverse=True)
    b.text(core.x + 76, y + 15, 394, "检索服务  ·  逐册核对", color=teal.on_accent, size=27, weight=700)
    stages = [("定位版本", "按题名查找，再核对作者、年份和版次。"),
              ("定位单册", "找到馆藏条码、分馆和排架位置。"),
              ("判断可借性", "核对借出、预约和馆内阅览限制。")]
    for i, (title, detail) in enumerate(stages):
        row = y + 86 + i * 82
        b.text(core.x + 22, row, 452, f"0{i+1}   {title}", size=22, weight=700, color=teal.ink)
        b.text(core.x + 22, row + 34, 452, detail, size=20, max_lines=1)

    def side(x, w, tone, icon, title, lines):
        c = b.colors(tone)
        area = b.box(x, core.cy - 120, w, 240, fill=c.tint, radius=16)
        b.icon(area.cx - 21, area.y + 22, icon, tone=tone, size=42)
        b.text(x, area.y + 78, w, title, size=23, align="center", weight=700, color=c.ink)
        b.text(x, area.y + 124, w, lines, size=20, line_height=31, align="center")
        return area

    entry = side(24, 160, "blue", "screen", "读者入口", "网页检索\n移动端\n馆内查询机")
    data = side(880, 176, "slate", "layers", "馆藏数据", "书目与版本\n条码与架位\n借还与预约")
    for a, z, request, reply in [(entry, core, "书名", "清单"), (core, data, "查记录", "状态")]:
        for offset, label in [(-84, request), (52, reply)]:
            b.text(a.right, core.cy + offset, z.x - a.right, label, size=20, align="center",
                   color=blue.ink, max_lines=1)
        b.connector([(a.right + 6, core.cy - 46), (z.x - 6, core.cy - 46)], tone="blue")
        b.connector([(z.x - 6, core.cy + 46), (a.right + 6, core.cy + 46)], tone="blue")
    y = core.bottom + 30
    b.text(24, y, 1032, "同一版本的三册书，读者会看到什么？", size=24, weight=700)
    for i, (state, title, body) in enumerate([
            ("done", "可外借", "东馆二层 · A 区 03 架"),
            ("blocked", "已借出", "西馆一层 · 可以预约"),
            ("pending", "状态待核对", "记录未同步 · 请联系馆员")]):
        x = 24 + 348 * i
        b.box(x, y + 52, 336, 106, fill=blue.tint)
        b.status(x + 18, y + 68, 300, title, state=state, size=22)
        b.text(x + 18, y + 110, 300, body, size=20, color=SUB, max_lines=1)
    return b


def layers():
    """共同标识横跨三层，层内对象按归属排列。"""
    b = Board(width=1024, margin=24)
    y = b.title("一次预约，三层各管什么？")
    groups = [
        ("读者入口", "blue", [("自助查询机", "查书、打印架位单"), ("移动端", "预约、出示取书码"),
                             ("桌面网页", "按版本和分馆筛选")]),
        ("办理服务", "purple", [("预约与排队", "核对资格，按申请时间排队"),
                               ("取书与取消", "核验取书码，取消后释放名额")]),
        ("基础记录", "teal", [("书目", "书名、版本"), ("馆藏", "条码、架位"),
                             ("借阅", "借出、归还"), ("预约", "顺序、期限")]),
    ]
    for title, tone, items in groups:
        c = b.colors(tone)
        b.box(24, y, 976, 122, fill=c.tint, radius=16)
        b.box(24, y, 166, 122, fill=c.accent, radius=16)
        b.text(24, y + 43, 166, title, size=25, align="center", color=c.on_accent, weight=700)
        width = 810 / len(items)
        for i, (name, detail) in enumerate(items):
            x = 190 + i * width
            if i:
                b.box(x, y + 26, 1.5, 70, fill=c.edge, radius=0)
            b.text(x + 6, y + 22, width - 12, name, size=23, align="center", weight=700)
            b.text(x + 6, y + 65, width - 12, detail, size=20, align="center", color=SUB, max_lines=1)
        y += 138
    b.band(24, y, 976, "三层共用", "用同一个预约号关联申请、取书和取消记录，便于追查每次变更。")
    return b


def roadmap():
    """突出当前阶段。两种异常的影响范围不同，只有记录不符时才暂停扩点。"""
    b = Board(width=1040, margin=24)
    y = b.title("什么时候能增设取书点？", "分隔线下是各阶段的放行条件。")
    stages = [
        dict(title="馆内测试", tag="已完成", tone="teal",
             body="馆员逐格试取，核对柜门编号和借阅记录。", footer="每格能开门，归还记录一致"),
        dict(title="单馆试用", tag="进行中", tone="blue", variant="focus",
             body="开放一组柜门。每天核对取书、超时和人工处理记录。", footer="每笔异常都能追溯并完成复核"),
        dict(title="增设取书点", tag="待启动", tone="slate",
             body="各馆分批开放。先确定负责人和故障处理办法。", footer="值班员能独立完成故障演练"),
    ]
    # 直接连接独立模块，避免再套一层同义的分组标题。
    width = 308
    h = max(b.card_height(width, size=21, **step) for step in stages)
    cells = [b.card(24 + 342 * i, y, width, size=21, height=h, **step)
             for i, step in enumerate(stages)]
    for left, right in zip(cells, cells[1:]):
        b.connector([(left.right + 5, left.cy), (right.x - 5, right.cy)], tone="blue")
    active = cells[1]
    y = active.bottom + 68
    orange = b.colors("orange")
    b.text(24, y, 992, "遇到异常，停一格还是暂停扩点？", size=24, weight=700)
    fault = b.box(24, y + 56, 476, 110, fill=orange.tint)
    b.text(44, fault.y + 16, 436, "柜门打不开", size=23, color=orange.ink, weight=700)
    b.text(44, fault.y + 58, 436, "停用对应柜格。由服务台核对后人工交书。", size=21)
    mismatch = b.box(516, y + 56, 500, 110, fill=orange.tint)
    b.text(536, mismatch.y + 16, 460, "取书与借阅记录不一致", size=23, color=orange.ink, weight=700)
    b.text(536, mismatch.y + 58, 460, "暂停扩点。核对受影响的记录，回到单馆试用。", size=21)
    b.connector([(930, mismatch.y - 3), (930, active.bottom + 35), (active.cx, active.bottom + 35),
                 (active.cx, active.bottom + 4)], tone="orange", dashed=True)
    b.text(562, active.bottom + 3, 342, "复核后继续试用", size=19, color=orange.ink, weight=600)
    return b


def breakdown():
    """共用一条刻度。突出样本差额，避免暗示先后或改善。"""
    b = Board(width=1024, margin=24)
    samples = [("第一组", 120, 10, "slate"), ("第二组", 80, 10, "blue")]
    first, second = [total / count for _, total, count, _ in samples]
    delta = first - second
    y = b.title("两组读者平均每笔等多久？", "同一取书点，两组样本各十笔。")
    blue = b.colors("blue")
    b.box(24, y, 566, 276, fill=blue.tint, radius=18)
    for i, (label, total, count, tone) in enumerate(samples):
        top = y + 24 + 126 * i
        value = total / count
        c = b.colors(tone)
        b.text(48, top, 110, label, size=22, weight=700)
        b.text(180, top, 376, f"合计 {total} 分钟 ÷ {count} 笔", size=20, color=SUB, align="right")
        length = 362 * value / max(first, second)
        b.box(48, top + 54, length, 32, fill=c.accent, radius=8)
        b.text(48 + length + 16, top + 48, 136, f"{value:g} 分钟", size=27, weight=700, color=c.ink)
    b.box(606, y, 394, 276, fill=blue.accent, radius=18)
    for offset, value, size in [(22, "第二组平均每笔少等", 23), (66, f"{delta:g} 分钟", 60),
                                (169, f"{first:g} − {second:g} = {delta:g} 分钟", 22),
                                (213, f"比第一组少  {delta:g} ÷ {first:g} ≈ {delta / first:.1%}", 21)]:
        b.text(634, y + offset, 342, value, size=size, weight=700 if size >= 23 else 500,
               color=blue.on_accent, max_lines=1)
    b.band(24, y + 294, 976, "适用范围", "只比较这两组记录。材料未说明抽样时段和计时起止点。", tone="orange")
    return b


@dataclass(frozen=True)
class Example:
    build: Callable[[], Board]
    name: str
    material: str
    decision: str
    check: str


# 原材料、选择理由和检查项在预览中独立展示，避免混入读者看到的画板。
CASES = {
    "guide": Example(guide, "操作指引", "报名要选场次、填人数、核名单、留联系方式、查结果。候补者要等通知，凭码和人工核对都能签到。",
                     "四个输入项共用一行填写示例。把提交动作放在分岔处，两种通知各自说明下一步。",
                     "沿候补分支读一遍，能否判断现在该不该出发？"),
    "cards": Example(cards, "能力全景", "查询、预约和变更取书点可以分别办理。读者还可以查到期日、续借、核对还书记录。",
                     "按来馆前和借书后的需要分组，让读者从任意一张卡进入。并列服务不编号。",
                     "从“续借一本书”开始读，能否独立找到办理条件和结果？"),
    "comparison": Example(comparison, "分析矩阵", "有的请求没人接，同类请求排序不同，进度变化后提交人还在等。每类问题都要说清改法和验证办法。",
                          "一行追踪一个问题。优先找改法，因此只给建议列配蓝色表头，复核方法紧邻建议。",
                          "查最窄一列的末行和标签，再横读同一行，确认检查方法能验证建议。"),
    "swimlanes": Example(swimlanes, "角色交接", "读者交凭条，服务台查台账，馆员复核后回告。仍有异议时，凭原编号继续查。",
                         "一行对应一个角色，交接线注明传递的凭证，回告用虚线沿外缘返回。",
                         "只看箭头和标签，能否说出谁把什么交给谁？"),
    "architecture": Example(architecture, "产品全景", "同一版本有三册书，可能在架、借出或记录尚未同步。读者只想知道哪本可以借。",
                            "沿查询和返回组织主轴。用青绿色突出逐册核对的服务，上方是筛选条件，下方展示查询结果。",
                            "从书名追到一册书的架位，检查未同步的记录是否被误判为可借。"),
    "layers": Example(layers, "分层架构", "同一预约服务有三种入口，办理依赖书目、馆藏、借阅和预约记录。各层都要查到同一个预约号。",
                      "读者要查职责归属，按层归类。共用标识独立说明，不把三类入口连成先后顺序。",
                      "遮住颜色后，还能从层名区分入口、办理规则和数据吗？"),
    "roadmap": Example(roadmap, "阶段路线", "取书柜已通过馆内测试，正在单馆试用。异常必须复核后才能增加取书点。",
                       "蓝色突出当前阶段，分隔线下是放行条件。异常按影响范围分开，虚线标出复核后回到哪里。",
                       "现在进行到哪一步？遇到记录不符应暂停什么？"),
    "breakdown": Example(breakdown, "计算说明", "同一取书点的两个样本各十笔，总等待时间分别为 120 和 80 分钟。",
                         "按同一尺度比较每笔用时，以第一组为基准计算差额和百分比，标明缺失的抽样条件。",
                         "能否从合计时间和笔数独立算出平均值、差额和相对差异？"),
}


def gallery(names, diagrams):
    """生成可独立打开的纯文本页面。图形和文字全部内联，无脚本和外部资源。"""
    nav, sections = [], []
    for key in names:
        case = CASES[key]
        nav.append(f'<a href="#{key}">{escape(case.name)}</a>')
        notes = "".join(f'<div><dt>{k}</dt><dd>{escape(v)}</dd></div>' for k, v in
                        [("原材料", case.material), ("为什么这样画", case.decision), ("检查", case.check)])
        sections.append(f'<section id="{key}"><div><h2>{escape(case.name)}</h2><code>{key}()</code>'
                        f'<dl>{notes}</dl></div><div class="board" tabindex="0" role="region" '
                        f'aria-label="{escape(case.name)}示例">{diagrams[key]}</div></section>')
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>语义卡片图解 · 设计示例</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#172750;background:#f6f8fd;font:16px/1.65 "PingFang SC",sans-serif}
main{max-width:1160px;margin:auto;padding:34px 26px}h1,h2,p,dd{margin:0}h1{font-size:30px}p,dd{color:#415172}
nav{display:flex;gap:8px 22px;flex-wrap:wrap;margin:18px 0}a{color:#304fca;text-underline-offset:5px}
a:hover,a:focus-visible{color:#142d95}section{display:grid;grid-template-columns:1fr 762px;gap:32px;
padding:32px 0;border-top:1px solid #d6deeb;scroll-margin:10px;align-items:start}
h2{font-size:22px}code{color:#536789;font:14px monospace}dl{font-size:15px;margin:12px 0}
dt{color:#304fca;font-weight:650;margin-top:14px}dl div:last-child dt{color:#08756c}
.board{background:white;border:1px solid #dbe3ef;border-radius:14px;overflow:auto;min-width:0}
svg{display:block;width:760px;height:auto}label{display:inline-block;padding:5px 14px;margin:0 6px 18px 0;
border:1px solid #ccd6ef;background:white;border-radius:8px;cursor:pointer;font-size:15px}
input{position:absolute;opacity:0}input:focus-visible+label,.board:focus-visible{outline:3px solid #f59e0b}
input:checked+label{background:#4361ee;border-color:#4361ee;color:white}
#wide:checked~section{grid-template-columns:minmax(0,1fr);gap:8px}#wide:checked~section svg{width:100%;min-width:960px}
#wide:checked~section dl{display:flex;gap:22px}dl>div{flex:1}
@media(max-width:1060px){section{grid-template-columns:minmax(0,1fr);gap:8px}dl{display:flex;gap:18px}.board{max-width:100%;width:fit-content}}
@media(max-width:700px){main{padding:18px 14px}dl,#wide:checked~section dl{display:block}h1{font-size:25px}nav{font-size:15px}}
</style><main><h1>飞书画板设计示例</h1><p>按读者的问题选图。示例使用合成材料，窄屏可横向滑动画板。</p><nav>""" + "".join(nav) + """</nav>
<input type="radio" name="size" id="doc" checked><label for="doc">正文宽度 · 760 px</label>
<input type="radio" name="size" id="wide"><label for="wide">放大查看</label>
""" + "".join(sections) + "</main></html>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--example", action="append", choices=CASES, help="Render just this example. Repeat to select several.")
    args = parser.parse_args()
    names = list(dict.fromkeys(args.example or CASES))
    diagrams = {key: CASES[key].build().to_svg() for key in names}
    files = {"index.html": gallery(names, diagrams)}
    for key, svg in diagrams.items():
        files[key + ".svg"] = svg
        files[key + ".html"] = (
            '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(CASES[key].name)}</title>'
            '<style>body{margin:0}svg{display:block;width:100%;height:auto}</style>'
            + svg + '</html>')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if any((args.output_dir / name).exists() for name in files):
        parser.error("Output already exists. Choose a fresh task directory.")
    for name, text in files.items():
        dest = args.output_dir / name
        with dest.open("x", encoding="utf-8") as handle:
            handle.write(text)
        if dest.suffix == ".svg":
            print(dest)


if __name__ == "__main__":
    main()
