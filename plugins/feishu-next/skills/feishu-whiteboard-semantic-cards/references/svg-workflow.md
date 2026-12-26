# SVG 绘图与预览

## 路径与组件

先将 `SKILL_DIR` 设为本轮读取的 `SKILL.md` 所在目录，`TASK_DIR` 设为已确定并创建的本次产物目录。下面的命令使用这两个实际路径；不依赖当前工作目录或其他项目的脚本。

`scripts/board_svg.py` 只依赖 Python 标准库。文字保留为 `<text>`，边框、连线和图标使用几何元素。用 `python3 -B` 运行脚本，避免在技能目录留下字节码。SVG 生成前会检查元素和资源引用，拒绝图片、嵌入数据和外部引用。这个检查不代替实际排版验收。

## 从实际材料生成图

以带示例的步骤卡起步，保存为任务目录里的 `draw_diagram.py`。把示例替换为实际材料，按内容选择列数。卡片高度和分隔线由组内各行共同计算。

```python
import sys
from board_svg import Board

board = Board(width=1200)
y = board.title("借阅申请", "选定版本，再确认取书地点。")
group = board.group(40, y, 1120, "提交前核对", [
    dict(number=1, title="确认版本", body="核对书名、作者和出版年份。", footer="示例  第二版"),
    dict(number=2, title="选择分馆", body="查看可以取书的开放时间。", footer="示例  南馆服务台"),
], columns=2, tone="blue")
board.band(40, group.bottom + 18, 1120, "收到通知后", "按通知中的地点和有效期取书。", tone="teal")
board.save(sys.argv[1])
```

从任意任务工作目录运行，显式提供模块位置与产物路径：

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 -B "$TASK_DIR/draw_diagram.py" "$TASK_DIR/diagram.svg"
```

### 按内容选组件

坐标和字号使用 SVG 画布单位。`text()` 的 y 为文字框顶部。矩形、文字、卡片与分区等组件返回 `Box`，用 `.bottom`、`.right`、`.cx` 和 `.cy` 定位后续内容或连线。

- `title(title, subtitle, inline=True)` 在空间充足时把短说明放在标题旁。需要留在下一行时传 `inline=False`。
- `group(x, y, width, title, items, columns=2, tone="blue", note="", gap=16, size=20)` 画浅底分区。每项提供 `title` 和 `body`，可加 `number`、`tag`、`footer`、`size`、`tone` 和 `variant`。同行对齐正文与底注，标题、正文和底注分别按最长内容留空间。默认尝试从短标题列借少量宽度，只在能缩短整组时采用。依赖固定等宽坐标的旧脚本传 `fit_titles=False`。
- 单行有顺序的步骤可用 `ordered=True`，实际列宽决定箭头起止位置，间距至少 14。多行流程用显式连接器。并列功能不加顺序线。
- `card(x, y, width, title, body, ...)` 默认白卡配细边，带编号时显示圆形或胶囊编号，省略编号时用短色条。`tag` 是短标签，同行放不下时下移；`footer` 用分隔线与正文分开。需要实色卡头时指定 `variant="solid"`。旧脚本如按旧版卡高手动定位，重算 `card_height(width, title, body, ...)`，或使用实色变体。测量和绘制传入同一组排版参数。
- `chip(x, y, label, tone="blue", max_width=...)` 放短标签。`status(x, y, width, label, state=...)` 用 `done`、`attention`、`blocked`、`pending` 区分完成、注意、受阻和待定。文字交代实际含义，避免靠颜色猜测。
- `icon(x, y, kind, tone="blue", size=36)` 支持 `user`、`screen`、`search`、`layers`、`book`，在深色底上可用 `inverse=True`。图标由基本图形构成，旁边配对象名。没有合适图标时用文字。
- `rail()` 接受任意数量的 `{key, label, tone, active, badge}` 项。跨图导航可将未涉及项置灰。`band()` 承载整组共用的条件或结论。
- 自行拼装容器时用 `cell = board.box(...)`，再用 `board.text(..., within=cell)` 检查文字框是否越过容器。`connector([(a.right+6, a.cy), (b.x-6, b.cy)], tone="blue")` 可连接水平相邻的卡片，末段至少留 12 个单位。用 `dashed=True` 表示已说明含义的虚线。
- `Board(palette=...)` 沿用 `(主色, 浅底)` 十六进制颜色对。`board.colors(tone)` 提供 `accent`、`tint`、`edge` 和 `ink`，分别用于强调、浅底、边线和深色字。
- 过小的卡片、过长的单行标签和超过 `text(..., max_lines=...)` 的正文会抛出 `LayoutError`。先加宽或换行，再考虑拆组。脚本按字宽估算，仍需检查实际字体下的换行、对齐和遮挡。
- `save()` 根据内容确定高度，默认拒绝覆盖已有文件；迭代使用任务内的新文件名或明确指定 `overwrite=True`。

### 长行名和状态共存的矩阵

首列填行名，已有编号用 `row_keys`，标签用 `row_tags`。列宽用相对权重 `weights` 分配。先给编号留宽，行名和标签一起参与行高计算。正文中原有的“—”单独居中，保留原稿约定的含义。缺数据、未核实和不适用需要区分时写明原因。按返回框的 `.bottom` 继续排版。例如：

```python
from board_svg import Board

board = Board()
y = board.title("借阅状态冲突时怎么办？")
table = board.matrix(40, y, 1120, ["读者看到的情况", "要查的记录", "下一步"], [
    ("已还书，账户却仍显示在借", "还书凭条、收书台账", "核对归还时间后更新状态。"),
    ("检索显示可借，架上找不到书", "馆藏条码、最后盘点时间", "先标待核对，再请馆员查架。"),
], row_keys=["A", "B"], row_tags=["归还", "查找"], weights=[28, 32, 40], tones=["slate", "blue", "teal"])
board.band(40, table.bottom + 18, 1120, "证据不足", "保留待核对状态，记录下一次检查时间。")
```

### 按需查看八种示例

从 `scripts/render_examples.py` 的 `CASES` 可直接读原材料、版式理由和检查问题，再看同名函数。无需运行也能读懂决策。需要看实际排版时，用新目录生成纯文本参考页：

```bash
python3 -B "$SKILL_DIR/scripts/render_examples.py" --output-dir "$TASK_DIR/component-examples"
python3 -B "$SKILL_DIR/scripts/render_examples.py" --example guide --example comparison --output-dir "$TASK_DIR/selected"
```

| 名称 | 适用读法 | 重点观察 |
|---|---|---|
| `guide` | 多列操作指引 | 五个步骤、填写示例、结果分支和例外 |
| `cards` | 能力全景 | 可任选的服务按职责分组 |
| `comparison` | 问题分析矩阵 | 长行名、标签与核查方法 |
| `swimlanes` | 角色交接 | 凭证的传递和结果回告 |
| `architecture` | 产品全景 | 核心处理、数据来源、配置和返回 |
| `layers` | 分层架构 | 组件归属与共用支撑 |
| `roadmap` | 阶段路线 | 当前进度、放行与暂停条件 |
| `breakdown` | 计算说明 | 同尺度比较、差额、分母和样本范围 |

打开 `index.html` 对照输入和结果。页面只含文字、样式和内联 SVG，可单独离线打开。单个案例另有同名 `.svg` 和 `.html`，可以直接查看可编辑图形。只借用合适的结构，避免把教学说明和案例数据带入正式图。

## 预览与核验

直接在宿主允许的浏览器中查看 SVG 或 HTML。不要生成、保存或嵌入位图、字体文件或二进制预览。没有渲染能力时保留代码和 SVG，说明视觉检查未完成，先不进入线上写回。

1. 在整图和目标文档宽度下看同一条流程。核对先后关系、依赖、回流和例外，确认线段没有穿字。
2. 定位每行最长标题和底部标签，确认它们全部落在所属单元格内，并检查下一行色块有没有遮字。分组内查最窄一列和最后一张卡片。
3. 检查中文标点、英文名、数字与单位的断行。字宽为估算，必要时调整列权重、断行和行高，重新渲染。最终仍以目标画板的实际显示为准。

## 进入飞书

保留可编辑 SVG 和生成脚本，将源稿、纯文本预览、目标和授权范围交给 `feishu-whiteboard-ops`。设计示例无需认证。线上读取、备份、写入和验证继续按运维流程执行，不把导出件收进技能包。
