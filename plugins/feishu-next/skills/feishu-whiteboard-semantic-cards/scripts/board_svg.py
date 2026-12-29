"""Small, local SVG layout components for editable Feishu whiteboard designs."""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from html import escape
import math
from pathlib import Path
import re
import unicodedata
from xml.etree import ElementTree as ET


PALETTE = {
    "blue": ("#4361EE", "#EFF3FF"),
    "purple": ("#784DEC", "#F4EFFF"),
    "teal": ("#008378", "#E4F8F4"),
    "orange": ("#F59E0B", "#FFF5E2"),
    "red": ("#DC3342", "#FFF0EF"),
    "green": ("#16A34A", "#EBFAEF"),
    "slate": ("#536A92", "#F2F5FB"),
}
INK, SUB = "#172750", "#394A6A"
TITLE_LINE = 34  # 24 号中文粗体在浏览器中含上下留量，行框可达 33。


class LayoutError(ValueError):
    """The proposed geometry cannot fit the supplied content."""


def check_vector(source):
    """绘图包只输出可读文字和几何图形，禁止在 SVG 中夹带图片、字体或外部资源。"""
    shapes = {"svg", "rect", "text", "circle", "line", "polyline", "polygon", "path", "g"}
    allowed = {f"{{http://www.w3.org/2000/svg}}{tag}" for tag in shapes}
    root = ET.fromstring(source)
    for node in root.iter():
        if node.tag not in allowed:
            raise ValueError("Use editable SVG text and geometry only")
        for name, value in node.attrib.items():
            if (name.rsplit("}", 1)[-1].lower() in {"href", "src", "style"}
                    or re.search(r"url\s*\(|data\s*:|base64\s*,", value, re.I)):
                raise ValueError("SVG resources must not be embedded or linked")


def _mix(first, second, amount):
    rgb = [round((1 - amount) * int(first[i:i+2], 16) + amount * int(second[i:i+2], 16))
           for i in (1, 3, 5)]
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def contrast(first, second):
    """两种不透明 sRGB 颜色的相对亮度对比度。"""
    def luminance(color):
        def linear(v):
            return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
        r, g, b = (linear(int(color[i:i + 2], 16) / 255) for i in (1, 3, 5))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    a, b = luminance(first), luminance(second)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


@lru_cache(maxsize=128)
def _shade(accent, background, ratio):
    """仅在浅底对比不足时，按小步长加深前景。"""
    for step in range(21):
        color = accent if not step else _mix(accent, "#101828", step / 20)
        if contrast(color, background) >= ratio:
            return color
    return "#000000" if contrast("#000000", background) >= ratio else "#FFFFFF"


@dataclass(frozen=True)
class Tone:
    accent: str
    tint: str
    edge: str
    ink: str

    @property
    def on_accent(self):
        """实色底保留原主色，亮底改配深字。"""
        if contrast("#FFFFFF", self.accent) >= 4.5:
            return "#FFFFFF"
        return INK if contrast(INK, self.accent) >= 4.5 else "#000000"

    @property
    def line(self):
        """细线在白色画布上保留足够的明暗差。"""
        return _shade(self.accent, "#FFFFFF", 3)


def text_width(text: str, size: float) -> float:
    """Conservative estimate, not a measurement of the installed font."""
    return sum(
        0 if unicodedata.combining(c) else size * (
            1 if unicodedata.east_asian_width(c) in "WF" else 0.62
        ) for c in text
    )


def _title_width(text: str, size: float) -> float:
    """标题的选字号、换行和同行间距共用同一估算，正文仍用 text_width。"""
    def em(c):
        # 箭头、破折号、省略号等在中文字体中常占一整格。
        if c in "MWm@%" or (not c.isascii() and unicodedata.category(c)[0] in "PS"):
            return 1.0
        if c in " Iil":
            return 0.4
        if "A" <= c <= "Z" or c in "w&":
            return 0.8
        return text_width(c, 1)

    # 预排的每一行都应能通过 text() 自身的宽度检查。
    return max(text_width(text, size), sum(em(c) for c in text) * size)


_OPENING = "（【《「『“‘([{"
_CLOSING = "，。；：、）】》」』”’！？,.!?:;)]}"
# 把成对标点附在相邻的词上。列宽足够时，英文标识与紧跟的中文标点一起换行。
_WORDS = re.compile(rf"[{re.escape(_OPENING)}]*(?:[A-Za-z0-9_./@%+\-]+|.)[{re.escape(_CLOSING)}]*")


def wrap_text(text: str, width: float, size: float) -> list[str]:
    return _wrap_text(text, width, size, text_width)


def _wrap_text(text, width, size, measure):
    if not math.isfinite(width) or not math.isfinite(size) or size <= 0 or width < size:
        raise LayoutError("Text needs positive font size and at least one full character of width")
    result = []
    for paragraph in str(text).split("\n"):
        paragraph_lines = []
        line = ""
        for token in _WORDS.findall(paragraph):
            pieces = list(token) if measure(token, size) > width else [token]
            for piece in pieces:
                if line and measure(line + piece, size) > width:
                    carry = ""
                    # Keep closing punctuation with preceding content, and
                    # opening punctuation with the content that follows it.
                    if piece in _CLOSING and len(line) > 1:
                        carry, line = line[-1], line[:-1]
                    while len(line) > 1 and line[-1] in _OPENING:
                        carry, line = line[-1] + carry, line[:-1]
                    paragraph_lines.append(line.rstrip())
                    line = carry
                    if measure(line + piece, size) > width:
                        raise LayoutError("Text column is too narrow to keep punctuation with its content")
                line += piece if line else piece.lstrip()
        paragraph_lines.append(line.rstrip())
        if len(paragraph_lines) == 1:
            result.extend(paragraph_lines)
            continue

        # 原断点两侧的空白已裁掉。借字后断点回到行内，按原文恢复分隔并计入宽度。
        previous, tail = paragraph_lines[-2:]
        prefix = paragraph.rstrip().removesuffix(tail)
        gap = prefix[len(prefix.rstrip()):]
        # 短尾行优先从上一处停顿分开，保留完整短语和英文标识。
        if measure(tail, size) < width * 0.4 and previous and not previous[-1].isascii():
            for pos in reversed([m.end() for m in re.finditer(r"[，。；！？]", previous)]):
                moved = (previous[pos:] + gap + tail).lstrip()
                if measure(previous[:pos], size) >= width * 0.35 and measure(moved, size) <= width:
                    paragraph_lines[-2:] = [previous[:pos], moved]
                    break
        if measure(paragraph_lines[-1], size) <= size * 2.1:
            previous = paragraph_lines[-2]
            if (len(previous) > 1 and previous[-1] not in _CLOSING and previous[-2] not in _OPENING
                    and unicodedata.east_asian_width(previous[-1]) in "WF"):
                moved = previous[-1] + gap + paragraph_lines[-1]
                if measure(moved, size) <= width:
                    paragraph_lines[-2], paragraph_lines[-1] = previous[:-1].rstrip(), moved
        result.extend(paragraph_lines)
    return result


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    width: float
    height: float

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height

    @property
    def cx(self):
        return self.x + self.width / 2

    @property
    def cy(self):
        return self.y + self.height / 2

    def contains(self, other):
        return (other.x >= self.x - 0.01 and other.y >= self.y - 0.01
                and other.right <= self.right + 0.01 and other.bottom <= self.bottom + 0.01)


@dataclass(frozen=True)
class _CardLayout:
    number_width: float
    title_width: float
    title_height: float
    tag_width: float
    tag_below: bool
    header_height: float
    body_y: float
    footer_height: float
    height: float


def _card_layout(width, title, body, *, size=20, number=None, tag="", footer="", variant="light"):
    """测量和绘制使用同一套留白、换行和脚注规则。"""
    if variant not in {"light", "solid", "focus"}:
        raise LayoutError("Use the light, solid or focus card variant")
    if number is not None and (not str(number).strip() or "\n" in str(number)):
        raise LayoutError("Use a short single-line card number")
    if tag and (not tag.strip() or "\n" in tag):
        raise LayoutError("Use a short single-line card tag")
    solid = variant == "solid"
    inner = width - (40 if solid else 32)
    number_w = max(32, text_width(str(number), 18) + 12) if number is not None else 0
    title_w = inner - (number_w + 10 if number_w else 0)
    tag_w = text_width(tag, 16) + 24 if tag else 0
    if tag_w > inner:
        raise LayoutError("Shorten the card tag or widen the card")
    title_lines = len(wrap_text(title, title_w, 24))
    below = False
    if tag:
        beside = title_w - tag_w - 12
        below = beside < 24 or len(wrap_text(title, beside, 24)) > title_lines
        if not below:
            title_w = beside
    title_h = title_lines * TITLE_LINE
    header = title_h + (38 if below else 0)
    header = max(60, header + 24) if solid else header + 22
    body_y = header + (20 if solid else 0)
    body_h = len(wrap_text(body, inner, size)) * size * 1.45
    footer_h = 18 + len(wrap_text(footer, inner, 18)) * 26 if footer else 0
    height = body_y + body_h + (20 if solid else 14) + footer_h
    return _CardLayout(number_w, title_w, title_h, tag_w, below, header, body_y, footer_h, height)


class Board:
    def __init__(self, width=1200, margin=40, palette=None):
        if not math.isfinite(width) or not math.isfinite(margin) or margin < 0 or width <= margin * 2:
            raise LayoutError("Canvas width must exceed twice its nonnegative margin")
        self.width, self.margin = width, margin
        self.palette = {**PALETTE, **(palette or {})}
        for colors in self.palette.values():
            if len(colors) != 2 or any(not re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors):
                raise ValueError("Palette entries need two six-digit hexadecimal colors")
        self.elements = []
        self.bottom = 0

    def colors(self, tone):
        accent, tint = self.palette[tone]
        return Tone(accent, tint, _mix(tint, accent, 0.28), _shade(accent, tint, 4.5))

    def _bounds(self, x, y, width, height):
        values = (x, y, width, height)
        if not all(math.isfinite(v) for v in values) or min(values) < 0:
            raise LayoutError("Coordinates and dimensions must be finite and nonnegative")
        if x + width > self.width + 0.01:
            raise LayoutError(f"Element at x={x:g} exceeds canvas width {self.width:g}")
        self.bottom = max(self.bottom, y + height)
        return Box(x, y, width, height)

    def box(self, x, y, width, height, *, fill="#FFFFFF", stroke="none", radius=12,
            dashed=False, stroke_width=1.5):
        if not all(math.isfinite(v) and v >= 0 for v in (radius, stroke_width)):
            raise LayoutError("Use a nonnegative corner radius and stroke width")
        area = self._bounds(x, y, width, height)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.elements.append(
            f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" '
            f'rx="{radius:g}" fill="{escape(fill, quote=True)}" '
            f'stroke="{escape(stroke, quote=True)}" stroke-width="{stroke_width:g}"{dash}/>'
        )
        return area

    def text(self, x, y, width, text, *, size=20, weight=400, color=INK, line_height=None,
             align="left", max_lines=None, within=None):
        lines = wrap_text(text, width, size)
        lh = line_height if line_height is not None else size * 1.45
        if not math.isfinite(lh) or lh < size:
            raise LayoutError("Line height must be finite and at least the font size")
        if max_lines is not None and len(lines) > max_lines:
            raise LayoutError(f"Text needs {len(lines)} lines; available: {max_lines}. Rework the layout")
        if within is not None and not within.contains(Box(x, y, width, len(lines) * lh)):
            raise LayoutError("Text exceeds its container. Widen the column or increase the row height")
        area = self._bounds(x, y, width, len(lines) * lh)
        if align not in {"left", "center", "right"}:
            raise ValueError("Text align must be left, center or right")
        anchor = {"left": "start", "center": "middle", "right": "end"}[align]
        xx = x if align == "left" else area.cx if align == "center" else area.right
        for index, line in enumerate(lines):
            self.elements.append(
                f'<text x="{xx:g}" y="{y + size + index * lh:g}" font-size="{size:g}" '
                f'font-weight="{weight}" fill="{escape(color, quote=True)}" '
                f'text-anchor="{anchor}">{escape(line)}</text>'
            )
        return area

    def title(self, title, subtitle="", *, tone="blue", inline=True):
        m = self.margin
        available = self.width - 2 * m - 24

        def fit(text, size):
            if _title_width(text, size) <= available:
                return text
            return "\n".join(_wrap_text(text, available, size, _title_width))

        size = next((s for s in (34, 32, 30) if _title_width(title, s) <= available), 34)
        self.box(m, 30, 8, 42, fill=self.palette[tone][0], radius=4)
        heading = self.text(m + 24, 28, available, fit(title, size), size=size, weight=700)
        end = heading.bottom
        if subtitle:
            offset = _title_width(title, size) + 32
            if (inline and "\n" not in title + subtitle
                    and offset + _title_width(subtitle, 20) + 16 <= available):
                self.text(m + 24 + offset, 28 + size - 20, available - offset,
                          subtitle, size=20, color=SUB)
            else:
                end = self.text(m + 24, end + 8, available, fit(subtitle, 18), size=18, color=SUB).bottom
        return max(end, 72) + 24

    def chip(self, x, y, label, *, tone="blue", size=16, max_width=None):
        c = self.colors(tone)
        w, h = text_width(label, size) + 24, size + 14
        if not label.strip() or "\n" in label or (max_width is not None and w > max_width):
            raise LayoutError("Use a short, single-line chip label that fits its container")
        area = self.box(x, y, w, h, fill=c.tint, stroke=c.edge, stroke_width=1, radius=h / 2)
        self.text(x + 8, y + 5, w - 16, label, size=size, weight=600, align="center",
                  color=c.ink, line_height=h - 6, max_lines=1)
        return area

    def icon(self, x, y, kind, *, tone="blue", size=36, inverse=False):
        """用简单几何图形绘制线图标，不依赖外部图标字体。"""
        lines = {
            "search": [[(15, 15), (22, 22)]],
            "user": [[(3, 22), (3, 18), (6, 15), (18, 15), (21, 18), (21, 22)]],
            "screen": [[(2, 3), (22, 3), (22, 17), (2, 17), (2, 3)],
                       [(12, 17), (12, 21)], [(7, 21), (17, 21)]],
            "layers": [[(2, 7), (12, 2), (22, 7), (12, 12), (2, 7)],
                       [(2, 12), (12, 17), (22, 12)], [(2, 17), (12, 22), (22, 17)]],
            "book": [[(12, 6), (7, 4), (2, 4), (2, 18), (7, 18), (12, 20),
                      (17, 18), (22, 18), (22, 4), (17, 4), (12, 6), (12, 20)]],
        }
        if kind not in lines or size <= 0:
            raise LayoutError("Choose a supported icon and a positive size")
        area = self._bounds(x, y, size, size)
        scale = size / 24
        stroke = "#FFFFFF" if inverse else self.colors(tone).ink
        style = (f'fill="none" stroke="{stroke}" stroke-width="{1.8 * scale:g}" '
                 'stroke-linecap="round" stroke-linejoin="round"')
        if kind in {"user", "search"}:
            cx, cy, r = (12, 7, 4.5) if kind == "user" else (10, 10, 7.5)
            self.elements.append(f'<circle cx="{x + cx*scale:g}" cy="{y + cy*scale:g}" '
                                 f'r="{r*scale:g}" {style}/>')
        for line in lines[kind]:
            points = " ".join(f"{x + dx*scale:g},{y + dy*scale:g}" for dx, dy in line)
            self.elements.append(f'<polyline points="{points}" {style}/>')
        return area

    def status(self, x, y, width, label, *, state, size=18):
        """文字说明状态，色盲及灰度阅读还可依靠形状辨认。"""
        marks = {"done": ("green", "✓"), "attention": ("orange", "!"),
                 "blocked": ("red", "×"), "pending": ("slate", "")}
        if state not in marks or not label.strip():
            raise LayoutError("Provide a status label and done, attention, blocked or pending")
        tone, mark = marks[state]
        c = self.colors(tone)
        h = len(wrap_text(label, width - 31, size)) * size * 1.45
        area = self._bounds(x, y, width, max(h, 22))
        self.box(x, y + 1, 20, 20, radius=10, fill=c.accent if mark else "#FFFFFF",
                 stroke=c.accent if mark else SUB)
        if mark:
            self.text(x, y + 1, 20, mark, size=15, line_height=20, weight=700,
                      align="center", color=c.on_accent)
        self.text(x + 31, y, width - 31, label, size=size)
        return area

    @staticmethod
    def card_height(width, title, body, *, tone="blue", **options):
        return _card_layout(width, title, body, **options).height

    def card(self, x, y, width, title, body, *, tone="blue", height=None, size=20,
             number=None, tag="", footer="", variant="light"):
        layout = _card_layout(width, title, body, size=size, number=number, tag=tag,
                              footer=footer, variant=variant)
        return self._draw_card(x, y, width, layout, title, body, tone=tone, height=height,
                               size=size, number=number, tag=tag, footer=footer, variant=variant)

    def _draw_card(self, x, y, width, layout, title, body, *, tone, size, height=None,
                   number=None, tag="", footer="", variant="light"):
        c = self.colors(tone)
        if height is not None and height + 0.01 < layout.height:
            raise LayoutError(f"Card '{title}' needs height {layout.height:g}, received {height:g}")
        h = layout.height if height is None else height
        solid = variant == "solid"
        focus = variant == "focus"
        colored_title = solid or focus
        pad = 20 if solid else 16
        area = self.box(x, y, width, h, fill=c.accent if focus else "#FFFFFF",
                        stroke=c.accent if colored_title else c.edge)
        tx = x + pad
        if solid:
            self.box(x, y, width, layout.header_height, fill=c.accent)
            self.box(x, y + layout.header_height - 12, width, 12, fill=c.accent, radius=0)
        elif not focus and number is None:
            self.box(x, y + 15, 5, 26, fill=c.accent, radius=2.5)
        if number is not None:
            nw = layout.number_width
            self.box(tx, y + 12, nw, 32, radius=16, fill="#FFFFFF" if colored_title else c.accent)
            self.text(tx, y + 15, nw, str(number), size=18, weight=700, align="center",
                      max_lines=1, color=c.ink if colored_title else c.on_accent)
            tx += nw + 10
        self.text(tx, y + 12, layout.title_width, title, size=24, line_height=TITLE_LINE,
                  weight=700, color=c.on_accent if colored_title else INK, within=area)
        if tag:
            tag_x = x + pad if layout.tag_below else area.right - pad - layout.tag_width
            tag_y = y + 12 + (layout.title_height + 8 if layout.tag_below else 0)
            self.chip(tag_x, tag_y, tag, tone=tone)
        self.text(x + pad, y + layout.body_y, width - 2 * pad, body, size=size,
                  color=c.on_accent if focus else SUB, within=area)
        if footer:
            line_y = area.bottom - layout.footer_height - 5
            divider = _mix(c.accent, c.on_accent, 0.38) if focus else "#DFE6F3"
            self.box(x + pad, line_y, width - 2 * pad, 1, fill=divider, radius=0)
            self.text(x + pad, line_y + 8, width - 2 * pad, footer, size=18, weight=500,
                      color=c.on_accent if focus else c.ink, line_height=26, within=area)
        return area

    def _group_rows(self, items, widths, tone, size):
        rows = []
        columns = len(widths)
        for i in range(0, len(items), columns):
            specs = [{"size": size, **item} for item in items[i:i + columns]]
            tones = [spec.pop("tone", tone) for spec in specs]
            layouts = [_card_layout(w, **spec) for w, spec in zip(widths, specs)]
            # 最长标题、正文和底注可能来自不同卡片。三段分别取最大值。
            start = max(m.body_y for m in layouts)
            foot = max(m.footer_height for m in layouts)
            row_h = start + max(m.height - m.body_y - m.footer_height for m in layouts) + foot
            row = []
            for spec, color, m in zip(specs, tones, layouts):
                self.colors(color)
                aligned = replace(m, body_y=start, footer_height=foot, height=row_h)
                row.append((spec, color, aligned))
            rows.append((row, row_h))
        return rows

    def group(self, x, y, width, title, items, *, columns=2, tone="blue", note="", gap=16,
              size=20, fit_titles=True, ordered=False):
        """按行对齐白卡。仅在确实缩短整组时，向短标题列借少量宽度。"""
        if not items or not isinstance(columns, int) or columns < 1 or gap < 0:
            raise LayoutError("A group needs cards, a positive column count and nonnegative gap")
        c = self.colors(tone)
        columns = min(columns, len(items))
        if ordered and (len(items) > columns or gap < 14):
            raise LayoutError("Automatic arrows need a single row and a gap of at least 14")
        inner = width - 32
        cw = (inner - (columns - 1) * gap) / columns
        widths = [cw] * columns
        rows = self._group_rows(items, widths, tone, size)
        if fit_titles and columns > 1:
            # 分别试算标题独占一行、标题与标签同行。只有整组变矮才借宽。
            needs = [cw * 0.88] * columns
            tagged = needs.copy()
            for i, item in enumerate(items):
                number = item.get("number")
                pad = 40 if item.get("variant") == "solid" else 32
                badge = max(32, text_width(str(number), 18) + 12) + 10 if number is not None else 0
                required = pad + badge + text_width(item["title"], 24) + 4
                col = i % columns
                needs[col] = max(needs[col], min(cw * 1.18, required))
                if item.get("tag"):
                    required += text_width(item["tag"], 16) + 24 + 12
                tagged[col] = max(tagged[col], min(cw * 1.18, required))
            for target in ([needs, tagged] if tagged != needs else [needs]):
                extra = sum(max(0, v - cw) for v in target)
                free = sum(max(0, cw - v) for v in target)
                if not 0 < extra <= free:
                    continue
                proposed = [v if v > cw else cw - (cw - v) * extra / free for v in target]
                try:
                    alternative = self._group_rows(items, proposed, tone, size)
                except LayoutError:
                    pass  # 原等宽方案已经通过测量，保留它。
                else:
                    if sum(h for _, h in alternative) < sum(h for _, h in rows):
                        widths, rows = proposed, alternative
        inline = (note and "\n" not in title + note
                  and text_width(title, 24) + text_width(note, 18) + 48 <= inner)
        title_h = len(wrap_text(title, inner, 24)) * TITLE_LINE
        note_h = len(wrap_text(note, inner, 18)) * 26 + 5 if note and not inline else 0
        top = 26 + title_h + note_h
        h = top + sum(row_h for _, row_h in rows) + (len(rows) - 1) * gap + 16
        area = self.box(x, y, width, h, fill=c.tint, stroke=c.edge, radius=16)
        self.text(x + 16, y + 12, inner, title, size=24, weight=700, color=c.ink,
                  line_height=TITLE_LINE, within=area)
        if note:
            self.text(x + 16, y + (18 if inline else 17 + title_h), inner, note,
                      size=18, line_height=26, color=SUB, align="right" if inline else "left", within=area)
        cy = y + top
        for row, row_h in rows:
            cx = x + 16
            for j, (spec, color, layout) in enumerate(row):
                cell = self._draw_card(cx, cy, widths[j], layout, tone=color, **spec)
                if ordered and j:
                    self.connector([(cx - gap + 1, cell.cy), (cx - 1, cell.cy)], tone=tone)
                cx = cell.right + gap
            cy += row_h + gap
        return area

    def matrix(self, x, y, width, headers, rows, *, weights=None, tones=None,
               row_tags=None, row_keys=None, size=18, gap=12):
        """按实际行数测量每格。首列先给已有编号留宽，再计算行名与标签的总高度。"""
        n = len(headers)
        if n < 2 or not rows or gap < 0 or any(len(row) != n for row in rows):
            raise LayoutError("Provide a rectangular matrix with at least two columns")
        if weights is None:
            weights = [1] * n
        if len(weights) != n or not all(math.isfinite(v) and v > 0 for v in weights):
            raise LayoutError("Choose one positive weight per column")
        if tones is None:
            tones = ["slate"] + ["blue"] * (n - 1)
        if row_tags is None:
            row_tags = [""] * len(rows)
        if row_keys is None:
            row_keys = [""] * len(rows)
        if len(tones) != n or len(row_tags) != len(rows) or len(row_keys) != len(rows):
            raise LayoutError("Match the column colors, row keys and row tags to the data")
        colors = [self.colors(tone) for tone in tones]
        usable = width - (n - 1) * gap
        widths = [usable * v / sum(weights) for v in weights]
        head_size = max(size + 1, 20)
        head_h = math.ceil(head_size * 1.45)
        line_h = math.ceil(size * 1.45)
        measured = []
        for i, row in enumerate([headers, *rows]):
            fs, lh = (head_size, head_h) if i == 0 else (size, line_h)
            tag = "" if i == 0 else row_tags[i - 1]
            key = "" if i == 0 else str(row_keys[i - 1])
            if key and (not key.strip() or "\n" in key):
                raise LayoutError("Use a short, single-line row key")
            key_space = max(26, text_width(key, 15) + 12) + 8 if key else 0
            if tag and (not tag.strip() or "\n" in tag or text_width(tag, 15) + 24 > widths[0] - 28):
                raise LayoutError("Widen the first column or put the long tag in the row label")
            text_widths = [w - 28 for w in widths]
            text_widths[0] -= key_space
            heights = [len(wrap_text(value, w, fs)) * lh for value, w in zip(row, text_widths)]
            if key:
                heights[0] = max(26, heights[0])
            heights[0] += 37 if tag else 0
            measured.append((row, key, tag, text_widths, heights, max(heights) + 24))
        height = sum(info[-1] for info in measured) + gap * len(rows)
        area = self._bounds(x, y, width, height)
        for i, (row, key, tag, text_widths, heights, h) in enumerate(measured):
            cx = x
            for j, (value, w, c) in enumerate(zip(row, widths, colors)):
                if i and j and value == "—":
                    cell = self.box(cx, y, w, h, stroke=colors[0].edge, dashed=True, radius=9)
                    self.text(cx + 14, cell.cy - line_h / 2, w - 28, value, size=size, color=SUB,
                              line_height=line_h, align="center", within=cell)
                    cx = cell.right + gap
                    continue
                cell = self.box(cx, y, w, h, fill=c.accent if not i else c.tint, radius=9)
                # 首列按整段（含标签）居中，其他正文顶对齐。
                top = y + ((h - heights[j]) / 2 if not j or not i else 12)
                tx = cell.right - 14 - text_widths[j]
                if not j and key:
                    badge = self.box(cx + 14, top, tx - cx - 22, 26, radius=13, fill=c.accent)
                    self.text(badge.x, top + 3, badge.width, key, size=15, line_height=20,
                              weight=700, align="center", color=c.on_accent, within=badge)
                self.text(tx, top, text_widths[j], value, size=size if i else head_size,
                          weight=700 if not i or not j else 400, color=INK if i else c.on_accent,
                          line_height=line_h if i else head_h, within=cell)
                if not j and tag:
                    self.chip(cx + 14, top + heights[j] - 29, tag, size=15, tone=tones[0], max_width=w - 28)
                cx += w + gap
            y += h + gap
        return area

    def band(self, x, y, width, label, body, *, tone="slate"):
        c = self.colors(tone)
        label_w = min(width * 0.32, max(84, text_width(label, 18) + 28))
        label_h = len(wrap_text(label, label_w - 24, 18)) * 26
        body_w = width - label_w - 48
        body_h = len(wrap_text(body, body_w, 20)) * 29
        h = max(label_h, body_h) + 32
        area = self.box(x, y, width, h, fill=c.tint, stroke=c.edge)
        self.box(x + 12 + label_w, y + 14, 1.5, h - 28, fill=c.edge, radius=0)
        self.text(x + 24, y + (h - label_h) / 2, label_w - 24, label,
                  size=18, line_height=26, color=c.ink, weight=700, align="center")
        self.text(x + label_w + 28, y + (h - body_h) / 2, body_w, body,
                  size=20, line_height=29)
        return area

    def rail(self, x, y, width, items, *, gap=10):
        if not items or gap < 0:
            raise LayoutError("Navigation needs items and a nonnegative gap")
        cw = (width - gap * (len(items) - 1)) / len(items)
        if cw < 88:
            raise LayoutError("Navigation is too dense; split it, shorten labels or omit it")
        label_lines = max(len(wrap_text(item["label"], cw - 16, 16)) for item in items)
        h = 40 + label_lines * 23 + 12
        area = self._bounds(x, y, width, h)
        for index, item in enumerate(items):
            xx = x + index * (cw + gap)
            c = self.colors(item.get("tone", "blue"))
            active = item.get("active", True)
            self.box(xx, y, cw, h, fill=c.tint if active else "#FFFFFF",
                     stroke=c.accent if active else "#B4BAC2", stroke_width=1.2,
                     dashed=not active, radius=10)
            color = c.ink if active else SUB
            self.text(xx + 8, y + 6, cw - 16, str(item["key"]), size=22,
                      weight=700, color=color, align="center", max_lines=1)
            self.text(xx + 8, y + 40, cw - 16, item["label"], size=16,
                      line_height=23, color=color, align="center")
            if item.get("badge"):
                badge = str(item["badge"])
                bw = text_width(badge, 12) + 16
                if bw > cw - 8 or y < 8:
                    raise LayoutError("Navigation badge needs a shorter label or more space")
                self.box(xx + cw - bw - 4, y - 8, bw, 22, fill="#FFFFFF", stroke=c.accent, radius=11)
                self.text(xx + cw - bw, y - 6, bw - 8, badge, size=12,
                          weight=700, color=c.ink, align="center", max_lines=1)
        return area

    def connector(self, points, *, tone="slate", dashed=False):
        if len(points) < 2:
            raise LayoutError("A connector needs at least two points")
        for x, y in points:
            self._bounds(x, y, 0, 0)
        x1, y1 = points[-2]
        x2, y2 = points[-1]
        length = math.hypot(x2 - x1, y2 - y1)
        if length < 12:
            raise LayoutError("The final connector segment needs at least 12 units for its arrowhead")
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        base_x, base_y = x2 - ux * 10, y2 - uy * 10
        arrow = [(base_x - uy * 5, base_y + ux * 5), (x2, y2),
                 (base_x + uy * 5, base_y - ux * 5)]
        for x, y in arrow:
            self._bounds(x, y, 0, 0)
        color = self.colors(tone).line
        dash = ' stroke-dasharray="7 5"' if dashed else ""
        path = " ".join(f"{x:g},{y:g}" for x, y in [*points[:-1], (base_x, base_y)])
        triangle = " ".join(f"{x:g},{y:g}" for x, y in arrow)
        self.elements.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.2"{dash}/>')
        self.elements.append(f'<polygon points="{triangle}" fill="{color}"/>')

    def to_svg(self):
        height = math.ceil(self.bottom + self.margin)
        source = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width:g}" height="{height}" '
                  f'viewBox="0 0 {self.width:g} {height}" font-family="Noto Sans SC, PingFang SC, sans-serif">\n'
                  f'<rect width="{self.width:g}" height="{height}" fill="#FFFFFF"/>\n'
                  + "\n".join(self.elements) + "\n</svg>\n")
        check_vector(source)
        return source

    def save(self, path, *, overwrite=False):
        target = Path(path)
        source = self.to_svg()
        with target.open("w" if overwrite else "x", encoding="utf-8") as handle:
            handle.write(source)
        return target
