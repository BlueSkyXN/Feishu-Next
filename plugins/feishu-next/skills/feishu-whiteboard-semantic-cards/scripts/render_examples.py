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
    b = Board()
    y = b.title("来图书馆前，哪些事可以在线办？", "找书时先确认版本，借书后可随时核对到期日。", tone="purple")
    before = b.group(40, y, 1120, "找书与取书", [
        dict(title="查哪家馆有书", tag="按版本", body="输入书名或作者，按版本和分馆筛选。", footer="结果  馆名、架位和可借状态"),
        dict(title="预约取书", tag="可预约", body="选中要借的书，指定取书地点后提交申请。", footer="结果  预约号和当前进度"),
        dict(title="改取书地点", tag="发出前", body="打开预约记录，改选分馆。书已发出时请联系服务台。", footer="结果  新的取书地点"),
    ], columns=3, tone="blue")
    after = b.group(40, before.bottom + 20, 1120, "借阅与归还", [
        dict(title="查到期日", tag="在借", body="打开在借书单，按归还日期排序。", footer="结果  每册书的到期日"),
        dict(title="续借一本书", tag="到期前", body="选中在借的书。\n有人排队预约时不能续借。", footer="结果  新到期日或未通过原因"),
        dict(title="核对还书记录", tag="归还后", body="对照还书凭条和账户记录，查看归还时间。", footer="结果  归还时间与收书分馆"),
    ], columns=3, tone="teal")
    b.band(40, after.bottom + 20, 1120, "记录有误", "带上借阅证和相关凭条，到服务台核对。", tone="orange")
    return b


def swimlanes():
    b = Board()
    y = b.title("借阅记录有误，谁来更正？", "读者提出问题，服务台查证，馆员更正后再请读者核对。", tone="blue")
    rows = [
        ("读者", "blue", "提交还书凭条", "写明书名、归还时间和分馆。", "核对更正结果", "收到通知后，凭受理编号查看记录。"),
        ("服务台", "purple", "受理并查找收书记录", "给出受理编号，按凭条查收书台账。", "交给馆员复核", "附上原始记录和不一致的字段。"),
        ("馆员", "teal", "核对借还明细", "确认入库时间和借阅人。", "更正并通知读者", "说明改了哪条记录、何时生效。"),
    ]
    pairs = []
    for role, tone, t1, body1, t2, body2 in rows:
        h = max(b.card_height(416, t1, body1), b.card_height(416, t2, body2))
        c = b.colors(tone)
        b.box(40, y, 112, h, fill=c.tint, stroke=c.edge)
        b.text(48, y + h / 2 - 15, 96, role, size=22, weight=700, color=c.ink, align="center")
        left = b.card(168, y, 416, t1, body1, tone=tone, height=h)
        right = b.card(652, y, 416, t2, body2, tone=tone, height=h)
        if pairs:  # 读者的第二张卡是回告终点，后两行才有同一角色内的顺序。
            b.connector([(left.right + 6, left.cy), (right.x - 6, left.cy)], tone=tone)
        pairs.append((left, right))
        y = right.bottom + 54
    reader, desk = pairs[0][0], pairs[1][0]
    b.connector([(reader.cx, reader.bottom + 4), (desk.cx, desk.y - 4)], tone="slate")
    b.chip(reader.cx + 16, reader.bottom + 12, "还书凭条", tone="slate")
    handoff, review = pairs[1][1], pairs[2][0]
    mid = handoff.bottom + 27
    b.connector([(handoff.cx, handoff.bottom + 4), (handoff.cx, mid),
                 (review.cx, mid), (review.cx, review.y - 4)], tone="slate")
    b.chip(530, mid - 15, "争议字段与原始记录", tone="slate")
    start, end = pairs[-1][1], pairs[0][1]
    b.connector([(start.right + 6, start.cy), (1122, start.cy), (1122, end.cy),
                 (end.right + 6, end.cy)], tone="orange", dashed=True)
    b.chip(1094, pairs[1][1].cy - 15, "回告", tone="orange")
    b.band(40, start.bottom + 24, 1120, "仍有疑问", "读者凭原受理编号补充凭证，服务台沿原记录继续核对。", tone="orange")
    return b


def comparison():
    b = Board()
    y = b.title("服务请求谁来接，哪条先办，进度怎么通知？",
                "每一步都留下记录，方便查清请求卡在哪里。")
    rows = [
        ("接到请求后找不到负责人", "消息分散在不同渠道，接手的人没有留下记录。", "统一登记请求类型和负责人。转交时写清接手人。", "新收和转交的请求都能查到当前负责人吗？"),
        ("同类请求次序不同", "谁先办取决于当时的口头沟通。", "按影响范围和紧急程度排序，记下改变次序的理由。", "同类请求的排序依据一致吗？"),
        ("进度已更新，提交人还在等消息", "办理记录变了，通知却没跟上。", "更新进度时通知提交人，并记录发出时间。", "进度更新后，多久发出通知？"),
    ]
    block = b.matrix(40, y, 1120, ["遇到的问题", "现在的做法", "建议怎么改", "怎么核对"], rows,
                     row_tags=["登记", "排序", "通知"], weights=[22, 24, 30, 24],
                     tones=["slate", "orange", "blue", "teal"])
    b.band(40, block.bottom + 20, 1120, "抽查方法",
           "挑两条同类请求，核对负责人和排序依据，再比对进度更新和通知发出的时间。", tone="blue")
    return b


def guide():
    """先按顺序填写，再按通知结果分支。"""
    b = Board(width=1400, margin=24)
    y = b.title("工作坊报名指南", "席位确认后再出发。候补期间，留意空位通知。", tone="purple")
    fields = [
        ("选择场次", "核对日期和地点。\n同一时段只选一场。", "周六上午 · 木工入门"),
        ("填写人数", "每人占一个席位。\n陪同者也要登记。", "儿童 1 人，陪同 1 人"),
        ("核对名单", "按实际到场人员登记。\n核对姓名和人数。", "名单共 2 人"),
        ("填写联系方式", "选择常用的接收方式。\n改期也从这里通知。", "电子邮件"),
        ("提交并查报名结果", "提交后打开报名记录。\n确认是否有席位。", "已确认，可查看报名码"),
    ]
    items = [dict(number=i, title=t, body=body, footer=ex)
             for i, (t, body, ex) in enumerate(fields, 1)]
    step = b.group(24, y, 1352, "提交报名", items, columns=5, note="按顺序核对五项，蓝字为示例", ordered=True)
    y = step.bottom + 20
    left = b.group(24, y, 666, "收到通知", [
        dict(title="已确认", tag="可入场", body="保留报名码和场次信息。\n出发前再核对一次地点。", footer="临时不去，请释放席位。"),
        dict(title="候补中", tag="等空位", body="暂时没有席位。\n有空位时按顺序通知。", footer="收到确认通知后再出发。"),
    ], tone="purple")
    right = b.group(710, y, 666, "到场签到", [
        dict(title="出示报名码", tag="常规", body="在本场入口扫码。\n核对参加人数后领材料。", footer="签到成功后不重复扫码。"),
        dict(title="人工核对", tag="例外", body="无法出示报名码时，\n向服务台提供报名信息。", footer="工作人员核实后登记入场。"),
    ], tone="teal")
    y = max(left.bottom, right.bottom) + 20
    b.box(24, y, 1352, 76, fill=b.colors("slate").tint)
    b.text(46, y + 22, 154, "临时有变化", size=22, weight=700)
    for x, state, label in [(220, "done", "取消成功，席位已释放"),
                            (576, "attention", "地点已变，请查最新通知"),
                            (972, "pending", "申请改期，等待场次确认")]:
        b.status(x, y + 25, 360, label, state=state, size=19)
    return b


def architecture():
    """按一次查询组织入口、处理、数据来源、设置和结果。"""
    b = Board(width=1400)
    y = b.title("馆藏检索  ·  从书名查到可借的那一本",
                "先匹配版本，再核对每册书的状态。实线表示查询与返回，虚线表示检索设置。", tone="teal")
    teal, purple = b.colors("teal"), b.colors("purple")
    center, cw = 444, 550
    b.box(center, y, cw, 84, fill=purple.tint, stroke=purple.edge)
    b.icon(center + 20, y + 23, "book", tone="purple")
    b.text(center + 76, y + 10, cw - 90, "检索设置", size=22, weight=700, color=purple.ink)
    b.text(center + 76, y + 44, cw - 90, "指定分馆、语言、版本，或只看当前可借的书。", size=18, color=SUB)
    y += 128
    b.connector([(center + cw / 2, y - 42), (center + cw / 2, y - 5)], tone="purple", dashed=True)

    def side(x, width, top, h, tone, icon, title, lines):
        c = b.colors(tone)
        box = b.box(x, top, width, h, fill=c.tint, stroke=c.edge, radius=18)
        b.icon(box.cx - 21, top + 26, icon, tone=tone, size=42)
        b.text(x + 8, top + 84, width - 16, title, size=22, align="center", color=c.ink, weight=700)
        b.box(x + 18, top + 134, width - 36, 1, fill=c.edge)
        b.text(x + 8, top + 154, width - 16, lines, size=18, line_height=32, align="center")
        return box

    reader = side(40, 126, y + 56, 246, "slate", "user", "读者", "输入书名\n查看位置")
    entry = side(222, 166, y + 40, 278, "blue", "screen", "查询入口", "网页检索\n移动端\n馆内查询机")
    core = b.box(center, y, cw, 358, stroke=teal.accent, radius=16)
    b.box(center, y, cw, 62, fill=teal.ink, radius=16)
    b.box(center, y + 44, cw, 18, fill=teal.ink, radius=0)
    b.icon(center + 20, y + 14, "search", size=34, inverse=True)
    b.text(center + 68, y + 14, cw - 88, "检索服务  ·  逐册核对", color="#FFFFFF", size=24, weight=700)
    stages = [("blue", "定位版本", "用题名查找，再按作者、年份和版次缩小范围。"),
              ("purple", "定位单册", "从选定版本找到馆藏条码、分馆和排架位置。"),
              ("teal", "判断可借性", "核对借出、预约和馆内阅览限制，标出可借单册。")]
    for i, (tone, title, detail) in enumerate(stages):
        row = y + 78 + i * 91
        c = b.colors(tone)
        b.box(center + 16, row, cw - 32, 80, fill=c.tint, radius=10)
        b.text(center + 32, row + 8, cw - 64, f"0{i+1}   {title}", size=20, weight=700, color=c.ink)
        b.text(center + 32, row + 41, cw - 64, detail, size=18, color=INK)
    data = side(1070, 290, y, 358, "green", "layers", "馆藏数据", "书目  ·  题名与版本\n馆藏  ·  条码与架位\n流通  ·  借还与预约")
    b.chip(data.cx - 75, y + 286, "按单册条码关联", tone="green", size=18, max_width=data.width - 36)
    for a, z, tone, request, reply in [(reader, entry, "blue", "书名", "结果"),
                                       (entry, core, "blue", "检索", "清单"),
                                       (core, data, "green", "查记录", "状态")]:
        for offset, label in [(-68, request), (46, reply)]:
            b.text(a.right, core.cy + offset, z.x - a.right, label, size=17, align="center",
                   color=b.colors(tone).ink, max_lines=1)
        b.connector([(a.right + 4, core.cy - 37), (z.x - 4, core.cy - 37)], tone=tone)
        b.connector([(z.x - 4, core.cy + 37), (a.right + 4, core.cy + 37)], tone=tone)
    y = core.bottom + 48
    b.connector([(core.cx, core.bottom + 3), (core.cx, y - 5)], tone="teal")
    b.box(40, y, 1320, 112, fill="#F6F8FC", stroke="#DCE3EB")
    b.text(62, y + 18, 224, "返回示例", weight=700, size=22)
    b.text(62, y + 57, 224, "同一版本，三册书", size=18, color=SUB)
    for x, state, title, body in [(320, "done", "可外借", "东馆二层  ·  A 区 03 架"),
                                  (660, "blocked", "已借出", "西馆一层  ·  可以预约"),
                                  (998, "pending", "状态待核对", "记录未同步  ·  请联系馆员")]:
        b.status(x, y + 19, 330, title, state=state, size=20)
        b.text(x, y + 57, 330, body, size=18, color=SUB)
    return b


def layers():
    b = Board(width=1320)
    y = b.title("预约服务的三层分工", "渠道负责展示，服务执行规则，馆藏与借阅记录提供依据。", tone="purple")
    groups = [
        ("读者入口", "blue", [
            ("自助查询机", "到馆查书、打印架位单。"),
            ("移动端", "查预约、出示取书码。"),
            ("桌面网页", "按版本和分馆筛选。")]),
        ("办理服务", "purple", [
            ("预约与排队", "核对预约资格，按申请时间排队。"),
            ("取书与取消", "核验取书码，取消后释放名额。")]),
        ("基础记录", "teal", [
            ("书目", "书名、作者、版本"),
            ("馆藏", "条码、分馆、架位"),
            ("借阅", "借出与归还时间"),
            ("预约", "顺序、取书期限")]),
    ]
    for title, tone, items in groups:
        cells = [dict(title=t, body=body) for t, body in items]
        block = b.group(40, y, 1240, title, cells, columns=len(cells), tone=tone)
        y = block.bottom + 18
    b.band(40, y, 1240, "各层共用", "用同一个预约号关联申请、取书和取消记录，便于追查每次变更。")
    return b


def roadmap():
    b = Board()
    y = b.title("自助取书柜什么时候能开放？", "满足本阶段的放行条件后，再扩大使用范围。", tone="teal")
    items = [
        dict(title="馆内测试", tag="已完成", tone="teal",
             body="馆员用测试书逐格试取，核对柜门编号和借阅记录。",
             footer="放行条件  每一格都能正确开门，归还后记录一致。"),
        dict(title="单馆试用", tag="进行中", tone="blue",
             body="先开放一组柜门。值班员逐日核对取书、超时和人工处理记录。",
             footer="放行条件  每一笔异常都能追查原因并完成复核。"),
        dict(title="增设取书点", tag="待启动", tone="purple",
             body="按分馆逐个开放。每个取书点先确认负责人和故障处理方式。",
             footer="放行条件  值班员能独立完成故障演练。"),
    ]
    step = b.group(40, y, 1120, "开放顺序", items, columns=3, tone="slate", gap=24, ordered=True)
    y = step.bottom + 22
    b.group(40, y, 1120, "试用中出现异常时", [
        dict(title="柜门打不开", body="暂停使用对应柜格，由服务台核对后人工交书。"),
        dict(title="取书和借阅记录不一致", body="先暂停扩大范围。核对受影响的记录后，回到单馆试用。"),
    ], tone="orange")
    return b


def breakdown():
    """图形长度、算式和结论共用同一组示例数据。"""
    b = Board()
    samples = [("调整前", 120, 10, "slate"), ("调整后", 80, 10, "teal")]
    before, after = [total / count for _, total, count, _ in samples]
    delta = before - after
    y = b.title(f"取书平均等待时间从 {before:g} 分钟降到 {after:g} 分钟",
                "同一取书点、同一时段，分别抽取十笔记录。等待时间从取号算到开始办理。", inline=False)
    b.box(40, y, 692, 282, fill="#F5F7FB", stroke="#D7DFEA", radius=16)
    b.text(62, y + 18, 632, "每笔平均等多久", size=23, weight=700)
    for i, (label, total, count, tone) in enumerate(samples):
        top = y + 74 + 98 * i
        value = total / count
        c = b.colors(tone)
        b.text(62, top + 2, 100, label, weight=700, color=c.ink)
        length = 400 * value / max(before, after)
        b.box(170, top, 400, 34, fill="#E1E7EF", radius=7)
        b.box(170, top, length, 34, fill=c.accent, radius=7)
        b.text(590, top - 1, 120, f"{value:g} 分钟", size=23, weight=700, color=c.ink)
        b.text(170, top + 45, 520, f"合计 {total} 分钟 ÷ {count} 笔 = {value:g} 分钟/笔", size=18, color=SUB)
    c = b.colors("teal")
    b.box(752, y, 408, 282, fill=c.tint, stroke=c.edge, radius=16)
    b.text(780, y + 18, 350, "平均每笔少等", size=23, weight=700, color=c.ink)
    b.text(780, y + 68, 350, f"{delta:g} 分钟", size=44, weight=700, color=c.ink)
    b.text(780, y + 149, 350, f"{before:g} − {after:g} = {delta:g} 分钟", color=INK)
    b.box(780, y + 196, 350, 1, fill=c.edge)
    b.text(780, y + 217, 350, f"降幅  {delta:g} ÷ {before:g} ≈ {delta / before:.1%}", size=21, weight=700, color=c.ink)
    b.band(40, y + 304, 1120, "适用范围", "只比较这两组记录。其他时段、其他分馆的等待时间还需另行统计。", tone="orange")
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
                     "报名有顺序，用编号和示例。收到两种不同通知后走不同分支，签到也有两种办法。",
                     "沿候补分支读一遍，能否判断现在该不该出发？"),
    "cards": Example(cards, "能力全景", "查询、预约和变更取书点可以分别办理。读者还可以查到期日、续借、核对还书记录。",
                     "按来馆前和借书后的需要分组，让读者从任意一张卡进入。并列服务不编号。",
                     "从“续借一本书”开始读，能否独立找到办理条件和结果？"),
    "comparison": Example(comparison, "分析矩阵", "有的请求没人接，同类请求排序不同，进度变化后提交人还在等。每类问题都要说清改法和验证办法。",
                          "一行追踪一个问题，用同一组列比较。行名和环节标签分开计算，长正文从顶部读起。",
                          "查最窄一列的末行和标签，再横读同一行，确认检查方法能验证建议。"),
    "swimlanes": Example(swimlanes, "角色交接", "读者交凭条，服务台查台账，馆员复核后回告。仍有异议时，凭原编号继续查。",
                         "一行对应一个角色，交接线注明传递的凭证，回告用虚线沿外缘返回。",
                         "只看箭头和标签，能否说出谁把什么交给谁？"),
    "architecture": Example(architecture, "产品全景", "同一版本有三册书，可能在架、借出或记录尚未同步。读者只想知道哪本可以借。",
                            "沿请求和返回组织主轴。检索条件放在上方，结果放在下方，核心服务才使用深色标题栏。",
                            "从书名追到一册书的架位，检查未同步的记录是否被误判为可借。"),
    "layers": Example(layers, "分层架构", "同一预约服务有三种入口，办理依赖书目、馆藏、借阅和预约记录。各层都要查到同一个预约号。",
                      "读者要查职责归属，按层归类。共用标识独立说明，不把三类入口连成先后顺序。",
                      "遮住颜色后，还能从层名区分入口、办理规则和数据吗？"),
    "roadmap": Example(roadmap, "阶段路线", "取书柜已通过馆内测试，正在单馆试用。异常必须复核后才能增加取书点。",
                       "按推进顺序排阶段。把当前状态放在标题旁，底部对齐放行条件，异常处理另列。",
                       "现在进行到哪一步？遇到记录不符应暂停什么？"),
    "breakdown": Example(breakdown, "计算说明", "同一取书点的两个样本各十笔，总等待时间分别为 120 和 80 分钟。",
                         "用同一把尺比较每笔用时，单列分钟差和相对降幅，保留分母及抽样范围。",
                         "能否从合计时间和笔数独立算出平均值、差额与降幅？"),
}


def gallery(names, diagrams):
    """生成可独立打开的纯文本页面。图形和文字全部内联，无脚本和外部资源。"""
    nav, sections = [], []
    for key in names:
        case = CASES[key]
        nav.append(f'<a href="#{key}">{escape(case.name)}</a>')
        notes = "".join(f'<div><dt>{k}</dt><dd>{escape(v)}</dd></div>' for k, v in
                        [("原材料", case.material), ("为什么这样画", case.decision), ("检查", case.check)])
        sections.append(f'<section id="{key}"><h2>{escape(case.name)}<code>{key}()</code></h2>'
                        f'<dl>{notes}</dl><div class="board" tabindex="0">{diagrams[key]}</div></section>')
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>语义卡片图解 · 设计示例</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f7fb;color:#1c293c;font:16px/1.6 "PingFang SC",sans-serif}
main{max-width:1380px;margin:auto;padding:28px 4%}h1,h2,p,dd{margin:0}h1{font-size:26px}p,dd{color:#48586f}
nav{display:flex;gap:8px;flex-wrap:wrap;margin:20px 0}a{color:#214fa8;text-decoration:none;border:1px solid #cbd8ee;background:white;border-radius:20px;padding:5px 14px}
a:hover,a:focus-visible{background:#e5eeff}section{padding:20px 0 28px;border-top:1px solid #d6deeb;scroll-margin:10px}
h2{font-size:22px}code{margin-left:14px;color:#566988;font:15px monospace}
dl{display:grid;grid-template-columns:1.2fr 1.2fr 1fr;gap:22px;font-size:15px;margin:12px 0 18px}
dt{color:#205c9e;font-weight:650}dl div:last-child dt{color:#08756c}
.board{background:white;border:1px solid #dbe3ef;border-radius:14px;overflow:auto}
svg{display:block;width:100%;min-width:820px;height:auto}
@media(max-width:800px){main{padding:16px}dl{grid-template-columns:1fr;gap:10px}a{font-size:14px;padding:4px 10px}}
</style><main><h1>语义卡片图解</h1><p>用合成材料演示版式选择。窄屏可以横向滑动画板。</p><nav>""" + "".join(nav) + "</nav>" + "".join(sections) + "</main></html>"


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
