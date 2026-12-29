"""Check observable layout and file behavior with synthetic content only."""

import importlib.util
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET


SCRIPTS = (Path(__file__).resolve().parents[2] / "plugins/feishu-next/skills"
           / "feishu-whiteboard-semantic-cards/scripts")
spec = importlib.util.spec_from_file_location("board_svg", SCRIPTS / "board_svg.py")
svg = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = svg
spec.loader.exec_module(svg)


class WhiteboardDesignTests(unittest.TestCase):
    def test_matrix_contains_multiline_first_column_with_and_without_tags(self):
        rows = [("接到读者的申请后没有找到对应的登记记录", "检查台账", "重新登记"),
                ("缺书", "按条码查询\n核对最后更新时间\n联系分馆", "标为待核实")]
        for tags in (None, ["待确认", "处理中"]):
            with self.subTest(tags=tags):
                b = svg.Board()
                table = b.matrix(40, 40, 1120, ["读者提出的问题", "办理记录", "动作"], rows,
                                 weights=[13, 42, 45], row_tags=tags)
                root = ET.fromstring(b.to_svg())
                cell = None
                cells = []
                for e in list(root)[1:]:
                    if e.tag.endswith("}rect"):
                        box = svg.Box(*(float(e.get(k)) for k in ("x", "y", "width", "height")))
                        if box.width > 100:
                            cell = box
                            cells.append(cell)
                        else:
                            self.assertTrue(cell.contains(box))
                    elif e.tag.endswith("}text"):
                        baseline = float(e.get("y"))
                        self.assertGreaterEqual(baseline - float(e.get("font-size")), cell.y)
                        self.assertLess(baseline, cell.bottom)
                self.assertEqual(9, len(cells))
                self.assertTrue(all(table.contains(box) for box in cells))
                self.assertGreater(cells[6].y, cells[3].bottom)
                content = "".join(t.text or "" for t in root.findall("{*}text"))
                self.assertIn(rows[0][0], content)
                for tag in tags or []:
                    self.assertIn(tag, content)

    def test_matrix_reserves_key_width_and_distinguishes_an_explicit_dash_from_zero(self):
        b = svg.Board()
        b.matrix(40, 40, 800, ["项目", "次数", "说明"], [["未核实的借阅记录", "0", "—"]],
                 weights=[20, 30, 50], row_keys=["B"], row_tags=["待查"])
        root = ET.fromstring(b.to_svg())
        labels = {t.text: t for t in root.findall("{*}text")}
        self.assertEqual(labels["—"].get("text-anchor"), "middle")
        self.assertEqual(labels["0"].get("text-anchor"), "start")
        self.assertEqual(len([r for r in root.findall("{*}rect") if r.get("stroke-dasharray")]), 1)
        first = next(t for text, t in labels.items() if text.startswith("未核实"))
        self.assertGreater(float(first.get("x")), float(labels["B"].get("x")) + 13)
        self.assertGreater(float(labels["待查"].get("y")), float(first.get("y")) + 26)
        with self.assertRaises(svg.LayoutError):
            b.matrix(40, 40, 800, ["项目", "说明"], [["说明", "1"]], row_keys=[])

    def test_invalid_table_and_text_bounds_fail_without_a_partial_cell(self):
        b = svg.Board()
        for options in [{"weights": [1, 0]}, {"tones": ["blue"]}, {"row_tags": ["过长" * 50]}]:
            with self.assertRaises(svg.LayoutError):
                b.matrix(40, 40, 800, ["字段", "说明"], [["申请", "条件"]], **options)
        with self.assertRaises(svg.LayoutError):
            b.matrix(40, 40, 800, ["字段", "说明"], [["只有一列"]])
        with self.assertRaises(svg.LayoutError):
            b.text(44, 54, 140, "第一行\n第二行", within=svg.Box(40, 40, 160, 55))
        self.assertEqual(([], 0), (b.elements, b.bottom))

    def test_step_group_borrows_width_and_only_connects_ordered_cards(self):
        fields = [dict(title=t, number=i, body="输入资料") for i, t in enumerate(
            ["选地点", "登记", "选时间", "核姓名", "提交并查报名结果"], 1)]
        def draw(**options):
            b = svg.Board(width=1400)
            frame = b.group(40, 40, 1320, "填写申请", fields, columns=5, note="按顺序", **options)
            return frame, ET.fromstring(b.to_svg())
        free, result = draw(ordered=True)
        fixed, original = draw(fit_titles=False)
        self.assertLess(free.height, fixed.height)
        self.assertIn(fields[-1]["title"], [e.text for e in result.findall("{*}text")])
        self.assertFalse(original.findall("{*}polygon"))
        self.assertEqual(len(result.findall("{*}polygon")), 4)
        labels = {e.text: e for e in result.findall("{*}text")}
        self.assertEqual(labels["填写申请"].get("y"), labels["按顺序"].get("y"))
        with self.assertRaises(svg.LayoutError):
            draw(ordered=True, gap=8)

    def test_title_moves_only_a_short_note_to_the_same_baseline(self):
        for note, inline in [("核对后提交", True), ("长说明" * 36, False), ("条件\n例子", False)]:
            b = svg.Board()
            b.title("填报说明", note)
            ts = ET.fromstring(b.to_svg()).findall("{*}text")
            self.assertEqual(ts[0].get("y") == ts[1].get("y"), inline)
            self.assertEqual("".join(e.text for e in ts[1:]), note.replace("\n", ""))

    def test_inline_subtitle_clears_wide_bold_titles(self):
        # 本机浏览器实测 34 号粗体的字宽，单位为 SVG 画布单位。独立于组件的估算。
        for title, rendered_width in [("WMS、OMS、CRM 对接", 398), ("WWWWWW", 197),
                                      ("WWW、WMS、MOM、MWM 系统", 554),
                                      ("订单→分配→拣货→复核→出货", 479),
                                      ("阶段一——部门填写——复核", 446),
                                      ("延期…重试…通过…确认…完成", 480)]:
            with self.subTest(title=title):
                b = svg.Board(width=1040, margin=24)
                body_y = b.title(title, "本周要处理的订单")
                b.box(24, body_y, 992, 60)
                root = ET.fromstring(b.to_svg())
                heading, note = root.findall("{*}text")
                self.assertEqual((heading.text, note.text), (title, "本周要处理的订单"))
                self.assertEqual(heading.get("y"), note.get("y"))
                gap = float(note.get("x")) - float(heading.get("x")) - rendered_width
                self.assertGreaterEqual(gap, 12)
                self.assertGreaterEqual(body_y - float(heading.get("y")), 24)

    def test_narrow_title_wraps_before_the_subtitle_and_body(self):
        title, subtitle = "WMS、OMS、CRM 对接", "本周要处理的订单"
        for width in (360, 390, 400, 402, 410, 420):
            with self.subTest(width=width):
                b = svg.Board(width=width, margin=24)
                body_y = b.title(title, subtitle)
                b.box(24, body_y, width - 48, 60)
                root = ET.fromstring(b.to_svg())
                labels = root.findall("{*}text")
                self.assertEqual(len(labels), 3)
                first, second, note = labels
                self.assertIn((first.text, second.text), [
                    ("WMS、OMS、", "CRM 对接"), ("WMS、OMS、CRM", "对接")])
                # 实测两种断点的首行宽度，窄画布不能把 CRM 留在已越界的第一行。
                first_width = 318 if first.text.endswith("CRM") else 237
                self.assertLessEqual(float(first.get("x")) + first_width, width)
                self.assertEqual(note.text, subtitle)
                self.assertLess(float(first.get("y")), float(second.get("y")) - 34)
                self.assertLess(float(second.get("y")), float(note.get("y")) - 18)
                self.assertGreaterEqual(body_y - float(note.get("y")), 24)

    def test_wide_symbols_in_a_subtitle_affect_fit_and_wrapping(self):
        subtitle = "订单→分配→拣货→复核→出货"
        for width, expected_lines in [(1040, 1), (440, 1), (310, 2)]:
            with self.subTest(width=width):
                b = svg.Board(width=width, margin=24)
                body_y = b.title("流程", subtitle)
                heading, *lines = ET.fromstring(b.to_svg()).findall("{*}text")
                self.assertEqual(len(lines), expected_lines)
                self.assertEqual("".join(line.text for line in lines), subtitle)
                self.assertEqual(heading.get("y") == lines[0].get("y"), width == 1040)
                self.assertGreaterEqual(body_y - float(lines[-1].get("y")), 24)

    def test_title_reserves_both_text_widths_and_keeps_body_below_last_line(self):
        cases = [
            (660, "WMS、OMS、CRM 对接", "本周要处理的订单", True),
            (420, "接口状态", "WWWWWWWWWW", True),
            (1040, "WMS、OMS、CRM 对接", "本周要处理的订单", False),
        ]
        for width, title, subtitle, inline in cases:
            with self.subTest(width=width, inline=inline):
                b = svg.Board(width=width, margin=24)
                body_y = b.title(title, subtitle, inline=inline)
                b.box(24, body_y, width - 48, 60)
                root = ET.fromstring(b.to_svg())
                heading, note = root.findall("{*}text")
                self.assertEqual((heading.text, note.text), (title, subtitle))
                self.assertEqual(heading.get("x"), note.get("x"))
                self.assertGreater(float(note.get("y")) - float(note.get("font-size")),
                                   float(heading.get("y")))
                self.assertGreaterEqual(body_y - float(note.get("y")), 24)
                self.assertAlmostEqual(float(root.findall("{*}rect")[-1].get("y")), body_y)

        b = svg.Board(width=1040, margin=24)
        body_y = b.title("WMS、OMS、CRM 对接")
        self.assertEqual(len(ET.fromstring(b.to_svg()).findall("{*}text")), 1)
        self.assertAlmostEqual(body_y, 28 + 34 * 1.45 + 24)

    def test_chinese_punctuation_moves_with_an_english_name(self):
        text = "请查 QuickReview、核对内容。"
        lines = svg.wrap_text(text, 200, 20)
        self.assertTrue(any("QuickReview、" in line for line in lines))
        quoted = svg.wrap_text("已收到“预约成功”，还要再查一次。", 160, 20)
        self.assertTrue(all(not s.startswith(("”", "，")) and not s.endswith("“") for s in quoted))

    def test_binary_and_external_svg_resources_rejected_before_save(self):
        for fragment in ['<image/>', '<foreignObject/>', '<text style="color:red"/>',
                         '<rect fill="url(example)"/>', '<g href="example.svg"/>']:
            b = svg.Board()
            b.elements.append(fragment)
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "board.svg"
                with self.assertRaises(ValueError):
                    b.save(path)
                self.assertFalse(path.exists())
        b = svg.Board()
        b.text(40, 40, 500, "文字里的 <image> 仍是文字")
        self.assertIn("&lt;image&gt;", b.to_svg())

    def test_distributed_skill_resources_are_text(self):
        for path in SCRIPTS.parent.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                with self.subTest(name=path.name):
                    self.assertIn(path.suffix, {".md", ".py", ".yaml", ".svg", ".html"})
                    text = path.read_text(encoding="utf-8")
                    self.assertNotIn("\x00", text)
                    self.assertNotRegex(text, r"(?i)data:image/|;base64,")
                    if path.suffix == ".svg":
                        svg.check_vector(text)

    def test_light_cards_by_default_and_solid_emphasis_on_request(self):
        for variant in (None, "solid"):
            with self.subTest(variant=variant):
                b = svg.Board(palette={"theme": ("#234589", "#EEF4FF")})
                options = {"variant": variant} if variant else {}
                height = b.card_height(380, "书目", "核对版本", **options)
                area = b.card(20, 40, 380, "书目", "核对版本", tone="theme", **options)
                self.assertEqual(area.height, height)
                root = ET.fromstring(b.to_svg())
                title = next(t for t in root.findall("{*}text") if t.text == "书目")
                headers = [r for r in root.findall("{*}rect")
                           if float(r.get("width")) == area.width and float(r.get("height")) < area.height]
                if variant == "solid":
                    self.assertEqual(title.get("fill"), "#FFFFFF")
                    self.assertTrue(any(r.get("fill") == b.colors("theme").accent for r in headers))
                else:
                    self.assertEqual(title.get("fill"), svg.INK)
                    self.assertEqual(headers, [])
                    self.assertIn(b.colors("theme").edge, b.to_svg())

    def test_group_aligns_row_sections_with_different_longest_parts(self):
        b = svg.Board()
        cards = [
            dict(title="标题需要两行显示才能完整读清", body="甲", number=1, tag="待核", footer="示例甲"),
            dict(title="短标题", body="乙\n正文二\n正文三\n末行", number=2, footer="示例乙"),
            dict(title="另一项", body="丙", tag="已核", footer="示例丙\n附加条件\n末条"),
            dict(title="下一排", body="丁"),
        ]
        frame = b.group(40, 30, 1020, "办理步骤", cards, columns=3, tone="purple")
        root = ET.fromstring(b.to_svg())
        ys = {t.text: float(t.get("y")) for t in root.findall("{*}text")}
        self.assertEqual({ys["甲"], ys["乙"], ys["丙"]}, {ys["甲"]})
        self.assertEqual({ys["示例甲"], ys["示例乙"], ys["示例丙"]}, {ys["示例甲"]})
        self.assertLess(ys["待核"], ys["甲"])
        self.assertGreater(ys["示例甲"] - ys["末行"], 20)
        self.assertGreater(ys["下一排"] - ys["末条"], 24)
        self.assertLess(ys["丁"], frame.bottom)
        self.assertEqual(cards[0]["number"], 1)
        self.assertIn(b.colors("purple").tint, b.to_svg())

    def test_title_fitting_counts_short_tags_across_rows_without_sacrificing_alignment(self):
        # 四列各宽 261.5，编号、五字标题和标签合计需要 262。
        items = [dict(number=i, title="查库存", body="核对版本") for i in range(1, 9)]
        items[6].update(title="确认取书点", tag="当前")

        def render(fit):
            b = svg.Board()
            area = b.group(40, 40, 1120, "办理事项", items, columns=4, gap=14,
                           fit_titles=fit)
            root = ET.fromstring(b.to_svg())
            texts = root.findall("{*}text")
            ys = {t.text: float(t.get("y")) for t in texts}
            self.assertEqual(2, len({t.get("y") for t in texts if t.text == "核对版本"}))
            return area.height, ys["当前"] - ys["确认取书点"]

        fixed, stacked = render(False)
        fitted, inline = render(True)
        self.assertGreater(stacked, 24)
        self.assertLess(abs(inline), 8)
        self.assertLess(fitted, fixed)

    def test_highlight_fill_and_text_have_separate_color_roles(self):
        for tone in [*svg.PALETTE, "custom"]:
            with self.subTest(tone=tone):
                b = svg.Board(palette={"custom": ("#FFED93", "#FFFCE8")})
                colors = b.colors(tone)
                card = dict(title="当前环节", body="暂不开放", tag="试用", number=1,
                            footer="先查异常", tone=tone, variant="focus")
                height = b.card_height(480, **card)
                area = b.card(40, 40, 480, **card)
                self.assertEqual(area.height, height)
                b.matrix(40, area.bottom + 24, 820, ["阶段", "复核条件"],
                         [("试用", "逐项核实")], tones=["slate", tone])
                root = ET.fromstring(b.to_svg())
                blocks = root.findall("{*}rect")
                self.assertEqual(blocks[1].get("fill"), colors.accent)
                self.assertTrue(any(r.get("fill") == colors.accent and float(r.get("y")) > area.bottom
                                    for r in blocks))
                labels = {t.text: t.get("fill") for t in root.findall("{*}text")}
                for label in ("当前环节", "暂不开放", "先查异常", "复核条件"):
                    self.assertGreaterEqual(svg.contrast(labels[label], colors.accent), 4.5)
                self.assertGreaterEqual(svg.contrast(labels["试用"], colors.tint), 4.5)
                self.assertGreaterEqual(svg.contrast(colors.ink, "#FFFFFF"), 4.5)
                b.connector([(40, 20), (160, 20)], tone=tone)
                link = ET.fromstring(b.to_svg()).find("{*}polyline")
                self.assertGreaterEqual(svg.contrast(link.get("stroke"), "#FFFFFF"), 3)

    def test_contrast_uses_relative_luminance_and_preserves_usable_accents(self):
        self.assertEqual(svg.contrast("#000000", "#FFFFFF"), 21)
        self.assertEqual(svg.contrast("#123456", "#123456"), 1)
        self.assertAlmostEqual(svg.contrast("#4361EE", "#FFFFFF"), 5.02, places=2)
        b = svg.Board()
        for name in ("blue", "purple"):
            c = b.colors(name)
            self.assertEqual(c.line, c.accent)
            self.assertEqual(c.ink, c.accent)
        self.assertNotEqual(b.colors("orange").on_accent, "#FFFFFF")

    def test_focus_is_local_to_the_selected_item(self):
        b = svg.Board()
        items = [dict(title="收件", body="核对编号"),
                 dict(title="分流", body="先查类型", variant="focus", tag="当前"),
                 dict(title="回告", body="告知结果")]
        b.group(40, 40, 1120, "处理进度", items, columns=3)
        root = ET.fromstring(b.to_svg())
        panels = [r.get("fill") for r in root.findall("{*}rect")
                  if 300 < float(r.get("width")) < 400 and float(r.get("height")) > 60]
        self.assertEqual(panels, ["#FFFFFF", b.colors("blue").accent, "#FFFFFF"])
        self.assertFalse(root.findall("{*}polygon"))

    def test_card_measurement_accounts_for_wrapped_tag_and_footer(self):
        b = svg.Board()
        args = (248, "确认申请信息", "保留原文 & 符号")
        extra = dict(number=12, tag="待审核", footer="示例：登记日期与批准日期分开填写")
        h = b.card_height(*args, **extra)
        self.assertGreater(h, b.card_height(*args))
        with self.assertRaises(svg.LayoutError):
            b.card(40, 40, *args, height=h - 1, **extra)
        self.assertEqual(b.elements, [])
        b.card(40, 40, *args, height=h, **extra)
        lines = ET.fromstring(b.to_svg()).findall("{*}text")
        self.assertTrue(all(float(t.get("y")) < 40 + h for t in lines))
        self.assertIn(extra["footer"], "".join(t.text for t in lines))
        self.assertIn("保留原文 & 符号", "".join(t.text for t in lines))

    def test_multiline_headings_leave_room_for_glyphs_and_tag(self):
        b = svg.Board()
        title = "确认借阅证对应的有效分馆和服务时间"
        b.card(40, 40, 340, title, "正文", number=1, tag="先查资格")
        lines = ET.fromstring(b.to_svg()).findall("{*}text")
        headings = [t for t in lines if t.get("font-size") == "24"]
        self.assertGreater(len(headings), 1)
        self.assertEqual("".join(t.text for t in headings), title)
        ys = [float(t.get("y")) for t in headings]
        self.assertTrue(all(baseline - prev >= 24 * 1.4 for prev, baseline in zip(ys, ys[1:])))
        by_text = {t.text: float(t.get("y")) for t in lines}
        self.assertGreater(by_text["先查资格"], ys[-1] + 16)
        self.assertGreater(by_text["正文"], by_text["先查资格"] + 20)

    def test_group_rejects_unusable_layout_before_drawing(self):
        b = svg.Board()
        item = dict(title="确认", body="记录")
        for bad in [{"tag": "不可能容纳" * 30}, {"number": "1\n2"}, {"variant": "other"}]:
            with self.assertRaises(svg.LayoutError):
                b.group(40, 40, 500, "检查", [item, {**item, **bad}])
            self.assertEqual(b.elements, [])
        with self.assertRaises(svg.LayoutError):
            b.chip(40, 40, "标签", max_width=28)
        with self.assertRaises(svg.LayoutError):
            b.group(40, 40, 500, "检查", [item], columns=0)
        self.assertEqual(b.elements, [])

    def test_statuses_are_distinct_without_color_and_icons_stay_vector(self):
        b = svg.Board()
        for i, state in enumerate(("done", "attention", "blocked", "pending")):
            b.status(40, 40 + i * 42, 300, state, state=state)
        for j, name in enumerate(("screen", "layers", "user", "book", "search")):
            b.icon(360 + 60 * j, 40, name, inverse=(name == "search"))
        root = ET.fromstring(b.to_svg())
        texts = [t.text for t in root.findall("{*}text")]
        self.assertTrue({"✓", "×", "!", "pending", "done", "blocked", "attention"} <= set(texts))
        self.assertFalse(root.findall("{*}image"))
        self.assertIn("#FFFFFF", [p.get("stroke") for p in root.findall("{*}polyline")])
        with self.assertRaises(svg.LayoutError):
            b.status(40, 240, 300, "未知", state="other")

    def test_short_tail_wraps_at_a_natural_pause_when_possible(self):
        text = "统一登记请求，注明类型与责任人。"
        self.assertEqual(svg.wrap_text(text, 306, 20), ["统一登记请求，", "注明类型与责任人。"])

    def test_short_tail_keeps_separators_inside_the_new_line(self):
        # 断点分别落在空格前、空格后和第二处分隔处。
        for width in (180, 200, 215):
            with self.subTest(width=width):
                lines = svg.wrap_text("操作以空格分隔，开 关 停", width, 20)
                self.assertEqual(lines, ["操作以空格分隔，", "开 关 停"])
        self.assertEqual(svg.wrap_text("操作以空格分隔，开  关 停", 200, 20), ["操作以空格分隔，", "开  关 停"])
        self.assertEqual(svg.wrap_text("操作以空格分隔，开 ON、关", 200, 20), ["操作以空格分隔，", "开 ON、关"])
        self.assertEqual(svg.wrap_text("选项开 关", 60, 20), ["选项", "开 关"])
        self.assertEqual(svg.wrap_text("甲乙 丙", 40, 20), ["甲乙", "丙"])
        self.assertEqual(svg.wrap_text("核对 QuickReview、继续", 200, 20), ["核对", "QuickReview、继续"])

    def test_svg_and_matrix_reflow_match_an_explicit_break(self):
        def render(value):
            b = svg.Board()
            label = b.text(40, 40, 200, value, size=20)
            # 两列各宽 228，扣掉左右内边距后文字宽度均为 200。
            table = b.matrix(40, label.bottom + 12, 468, ["字段", "说明"],
                             [["命令", value], ["状态", "已知"]], size=20)
            texts = ET.fromstring(b.to_svg()).findall("{*}text")
            return label.height, table.height, [(t.text, t.get("y")) for t in texts]

        actual = render("操作以空格分隔，开 关 停")
        self.assertEqual(actual, render("操作以空格分隔，\n开 关 停"))
        self.assertEqual([text for text, _ in actual[2]].count("开 关 停"), 2)

    def test_wrap_preserves_content_and_fits_cjk_and_long_english(self):
        text = "核对 InteroperabilityAndConfiguration 与版本"
        lines = svg.wrap_text(text, 150, 20)
        self.assertEqual(text, "".join(lines))
        self.assertTrue(all(svg.text_width(line, 20) <= 150.01 for line in lines))

    def test_text_escaping_and_content_driven_canvas(self):
        b = svg.Board()
        b.text(40, 500, 800, 'A < B & C > D "校验"')
        root = ET.fromstring(b.to_svg())
        self.assertGreater(float(root.get("height")), 500)
        self.assertIn('A < B & C > D "校验"', "".join(root.itertext()))

    def test_chinese_wrap_avoids_orphaned_punctuation_and_single_character_tail(self):
        text = "用索引组织主题，保留原始来源。"
        lines = svg.wrap_text(text, 284, 20)
        self.assertEqual(text, "".join(lines))
        self.assertTrue(all(not line.startswith(tuple("，。；：、）！？")) for line in lines))
        self.assertGreater(len(lines[-1].rstrip("，。；：、）！？")), 1)
        self.assertTrue(all(svg.text_width(line, 20) <= 284 for line in lines))

    def test_fixed_card_overflow_fails_before_truncating(self):
        b = svg.Board()
        body = "保留来源、条件和动作。" * 15
        with self.assertRaises(svg.LayoutError):
            b.card(40, 100, 260, "说明", body, height=100)
        area = b.card(40, 100, 260, "说明", body)
        self.assertGreater(area.height, 100)
        text = "".join(ET.fromstring(b.to_svg()).itertext())
        self.assertIn(body, text.replace("\n", ""))

    def test_dense_navigation_and_text_line_limit_fail(self):
        b = svg.Board()
        with self.assertRaises(svg.LayoutError):
            b.rail(40, 100, 1120, [{"key": str(i), "label": "阶段"} for i in range(20)])
        with self.assertRaises(svg.LayoutError):
            b.text(40, 100, 120, "详细说明" * 10, max_lines=2)

    def test_navigation_accepts_non_numeric_keys_and_custom_palette(self):
        b = svg.Board(palette={"phase": ("#123456", "#F0F2F4")})
        b.rail(40, 100, 1120, [
            {"key": "A", "label": "形成", "tone": "phase"},
            {"key": "B", "label": "采用", "active": False},
        ])
        source = b.to_svg()
        self.assertIn("#123456", source)
        self.assertIn("形成", "".join(ET.fromstring(source).itertext()))

    def test_invalid_geometry_and_degenerate_connector_fail(self):
        b = svg.Board()
        for args in [(1190, 0, 100, 20), (40, -1, 10, 10), (40, 10, float("nan"), 20)]:
            with self.assertRaises(svg.LayoutError):
                b.box(*args)
        with self.assertRaises(svg.LayoutError):
            b.connector([(40, 50), (40, 50)])

    def test_save_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "design.svg"
            svg.Board().save(path)
            with self.assertRaises(FileExistsError):
                svg.Board().save(path)

    def test_examples_generate_parseable_local_artifacts_and_refuse_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            argv = [sys.executable, "-B", str(SCRIPTS / "render_examples.py"), "--output-dir", folder]
            result = subprocess.run(argv, capture_output=True, text=True)
            self.assertEqual(0, result.returncode, result.stderr)
            files = sorted(Path(folder).glob("*.svg"))
            self.assertEqual({p.stem for p in files},
                             {"cards", "swimlanes", "comparison", "guide", "architecture",
                              "layers", "roadmap", "breakdown"})
            gallery = (Path(folder) / "index.html").read_text()
            for item in Path(folder).iterdir():
                self.assertIn(item.suffix, {".svg", ".html"})
                raw = item.read_text(encoding="utf-8")
                self.assertNotRegex(raw, r"(?i)<(?:img|image|script|object|embed|foreignObject)\b|;base64,|url\s*\(")
            for path in files:
                root = ET.parse(path).getroot()
                svg.check_vector(path.read_text())
                self.assertIn(path.read_text().strip(), gallery)
                self.assertIn(path.read_text().strip(), path.with_suffix(".html").read_text())
                self.assertTrue(root.findall("{*}text"))
                for t in root.findall("{*}text"):
                    self.assertTrue(0 <= float(t.get("x")) < float(root.get("width")))
                    self.assertTrue(0 <= float(t.get("y")) < float(root.get("height")))
            before = {p: p.read_bytes() for p in Path(folder).iterdir()}
            result = subprocess.run(argv, capture_output=True, text=True)
            self.assertNotEqual(0, result.returncode)
            self.assertEqual(before, {p: p.read_bytes() for p in Path(folder).iterdir()})

    def test_breakdown_limits_claims_to_the_two_samples(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([sys.executable, "-B", str(SCRIPTS / "render_examples.py"),
                            "--output-dir", folder, "--example", "breakdown"], capture_output=True, check=True)
            root = ET.parse(Path(folder) / "breakdown.svg").getroot()
            words = "".join(t.text or "" for t in root.findall("{*}text"))
            self.assertNotRegex(words, r"同一时段|取号|开始办理|调整前|调整后")
            self.assertIn("同一取书点", words)
            self.assertIn("各十笔", words)
            self.assertIn("12 − 8 = 4 分钟", words)
            self.assertIn("33.3%", words)

    def test_example_selection_builds_a_standalone_text_gallery(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([sys.executable, "-B", str(SCRIPTS / "render_examples.py"),
                            "--output-dir", folder, "--example", "guide", "--example", "guide",
                            "--example", "comparison"], capture_output=True, check=True)
            gallery = (Path(folder) / "index.html").read_text()
            self.assertEqual(set(re.findall(r'<section id="(\w+)"', gallery)), {"guide", "comparison"})
            self.assertEqual(gallery.count("<svg "), 2)
            self.assertNotIn("src=", gallery)
            self.assertTrue(all(h.startswith("#") for h in re.findall('href="([^"]+)"', gallery)))


if __name__ == "__main__":
    unittest.main()
