# SVG 绘图与预览

## 路径与组件

先将 `SKILL_DIR` 设为本轮读取的 `SKILL.md` 所在目录，`TASK_DIR` 设为已确定并创建的本次产物目录。下面的命令使用这两个实际路径；不依赖当前工作目录或其他项目的脚本。

`scripts/board_svg.py` 只依赖 Python 标准库。文字保留为 `<text>`，边框、连线和图标使用几何元素。用 `python3 -B` 运行脚本，避免在技能目录留下字节码。SVG 生成前会检查元素和资源引用，拒绝图片、嵌入数据和外部引用。这个检查不代替实际排版验收。

## 从实际材料生成图

按关系选用组件。可以直接用 `box`、`text`、`connector` 组合，或只复用测量和换行。下面用一次申请示范怎样突出决定下一步的条件。保存到任务目录的 `draw_diagram.py`。

```python
import sys
from board_svg import Board

board = Board(width=1000, margin=24)
y = board.title("能改取书地点吗？")
online = board.card(468, y, 508, "尚未发出", "在线改选分馆，核对新的取书地点。", tone="teal")
desk = board.card(468, online.bottom + 18, 508, "已经发出", "请联系服务台。", tone="orange")
center = (online.cy + desk.cy) / 2
question = dict(title="先查配送状态", body="打开这笔预约的详情。", variant="focus")
check = board.card(24, center - board.card_height(344, **question) / 2, 344, **question)
board.box(check.right, center - 1, 418 - check.right, 2, fill=board.colors("blue").accent)
for target in (online, desk):
    board.connector([(418, center), (418, target.cy), (target.x - 4, target.cy)])
board.save(sys.argv[1])
```

从任意任务工作目录运行，显式提供模块位置与产物路径：

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 -B "$TASK_DIR/draw_diagram.py" "$TASK_DIR/diagram.svg"
```

### 按内容选组件

坐标和字号使用 SVG 画布单位。`text()` 的 y 为文字框顶部。矩形、文字、卡片与分区等组件返回 `Box`，用 `.bottom`、`.right`、`.cx` 和 `.cy` 定位后续内容或连线。

- `title(title, subtitle, inline=True)` 在空间充足时把短说明放在标题旁。需要留在下一行时传 `inline=False`。
- `group(x, y, width, title, items, columns=2, tone="blue", note="", gap=16, size=20)` 画浅底分区。每项提供 `title` 和 `body`，可加 `number`、`tag`、`footer`、`size`、`tone` 和 `variant`。同行对齐正文与底注。默认试算标题单独占行、与标签同行两种列宽，只在能缩短整组时向短列借宽。需要固定等宽时传 `fit_titles=False`。
- 单行有顺序的步骤可用 `ordered=True`，实际列宽决定箭头起止位置，间距至少 14。多行流程用显式连接器。并列功能不加顺序线。
- `card(x, y, width, title, body, ...)` 默认白卡配细边。`variant="solid"` 仅填充标题栏，`variant="focus"` 让整块用主色，适合当前阶段或关键判断。可在同一组里只强调某一项。短标签 `tag` 同行放不下时下移，`footer` 用细线与正文分开。手动定位时用同一组参数调用 `card_height(width, title, body, ...)`。
- `chip(x, y, label, tone="blue", max_width=...)` 放短标签。`status(x, y, width, label, state=...)` 用 `done`、`attention`、`blocked`、`pending` 区分完成、注意、受阻和待定。文字交代实际含义，避免靠颜色猜测。
- `icon(x, y, kind, tone="blue", size=36)` 支持 `user`、`screen`、`search`、`layers`、`book`，在深色底上可用 `inverse=True`。图标由基本图形构成，旁边配对象名。没有合适图标时用文字。
- `rail()` 接受任意数量的 `{key, label, tone, active, badge}` 项。跨图导航可将未涉及项置灰。`band()` 承载整组共用的条件或结论。
- 自行拼装容器时用 `cell = board.box(...)`，再用 `board.text(..., within=cell)` 检查文字框是否越过容器。`connector([(a.right+6, a.cy), (b.x-6, b.cy)], tone="blue")` 可连接水平相邻的卡片，末段至少留 12 个单位。用 `dashed=True` 表示已说明含义的虚线。
- `Board(palette={"brand": ("#4361EE", "#EFF3FF")})` 可增补或替换色系。用 `board.colors("brand")` 取色：`accent` 用于实色块，块上文字取 `on_accent`；`tint` 是浅底，`ink` 用于白底和浅底上的字，`edge` 用于细边。自配色时可用 `contrast(文字色, 底色)` 核对对比度。
- 过小的卡片、过长的单行标签和超过 `text(..., max_lines=...)` 的正文会抛出 `LayoutError`。先加宽或换行，再考虑拆组。脚本按字宽估算，仍需检查实际字体下的换行、对齐和遮挡。
- `save()` 根据内容确定高度，默认拒绝覆盖已有文件；迭代使用任务内的新文件名或明确指定 `overwrite=True`。

### 长行名和状态共存的矩阵

首列填行名，已有编号用 `row_keys`，标签用 `row_tags`。列宽用相对权重 `weights` 分配。先给编号留宽，行名和标签一起参与行高计算。正文中原有的“—”单独居中，保留原稿约定的含义。缺数据、未核实和不适用需要区分时写明原因。按返回框的 `.bottom` 继续排版。下面的独立脚本与前例用法相同，另选输出路径。

```python
import sys
from board_svg import Board

board = Board(width=1000, margin=24)
y = board.title("借阅状态冲突时怎么办？")
table = board.matrix(24, y, 952, ["读者看到的情况", "要查的记录", "下一步"], [
    ("已还书，账户却仍显示在借", "还书凭条、收书台账", "核对归还时间后更新状态。"),
    ("检索显示可借，架上找不到书", "馆藏条码、最后盘点时间", "先标待核对，再请馆员查架。"),
], row_keys=["A", "B"], row_tags=["归还", "查找"], weights=[28, 32, 40], tones=["slate", "blue", "teal"], size=20)
board.band(24, table.bottom + 18, 952, "证据不足", "保留待核对状态，记录下一次检查时间。")
board.save(sys.argv[1])
```

### 按需查看八种示例

从 `scripts/render_examples.py` 的 `CASES` 可直接读原材料、版式理由和检查问题，再看同名函数。无需运行也能读懂决策。需要看实际排版时，用新目录生成纯文本参考页：

```bash
python3 -B "$SKILL_DIR/scripts/render_examples.py" --output-dir "$TASK_DIR/component-examples"
python3 -B "$SKILL_DIR/scripts/render_examples.py" --example guide --example comparison --output-dir "$TASK_DIR/selected"
```

| 名称 | 适用读法 | 重点观察 |
|---|---|---|
| `guide` | 操作指引 | 整行填写示例、提交后的两个去向 |
| `cards` | 能力全景 | 可任选的服务按职责分组 |
| `comparison` | 问题分析矩阵 | 单列强调、长行名与核查方法 |
| `swimlanes` | 角色交接 | 凭证的传递和结果回告 |
| `architecture` | 产品全景 | 核心处理、数据来源、配置和返回 |
| `layers` | 分层架构 | 层内分栏、跨层共用标识 |
| `roadmap` | 阶段路线 | 当前阶段、局部停用和退回路径 |
| `breakdown` | 计算说明 | 同尺度比较、差额、分母和样本范围 |

打开 `index.html` 对照输入和结果。页面只含文字、样式和内联 SVG，可单独离线打开。用页面上的宽度选项比较正文内嵌和放大效果；需要精确复现某个显示宽度时，打开单例 `.html` 并调节视口。可编辑源稿是同名 `.svg`。只借用合适的结构，避免把教学说明和案例数据带入正式图。

## 预览与核验

直接在宿主允许的浏览器中查看 SVG 或 HTML。不要生成、保存或嵌入位图、字体文件或二进制预览。没有渲染能力时保留代码和 SVG，说明视觉检查未完成，先不进入线上写回。

1. 在整图和目标文档宽度下看同一条流程。核对先后关系、依赖、回流和例外，确认线段没有穿字。
2. 定位每行最长标题和底部标签，确认它们全部落在所属单元格内，并检查下一行色块有没有遮字。分组内查最窄一列和最后一张卡片。
3. 检查中文标点、英文名、数字与单位的断行。字宽为估算，必要时调整列权重、断行和行高，重新渲染。最终仍以目标画板的实际显示为准。

## 进入飞书

保留可编辑 SVG 和生成脚本，将源稿、纯文本预览、目标和授权范围交给 `feishu-whiteboard-ops`。设计示例无需认证。线上读取、备份、写入和验证继续按运维流程执行，不把导出件收进技能包。
