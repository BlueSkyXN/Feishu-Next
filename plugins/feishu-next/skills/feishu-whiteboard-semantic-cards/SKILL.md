---
name: feishu-whiteboard-semantic-cards
description: Use when designing or restyling a Feishu/Lark whiteboard from notes or a visual reference (飞书画板设计、语义卡片图解、浅彩图解、流程分支、架构、对照、数据说明). Choose layout and color for the reader and preview editable SVG at document width. Use feishu-whiteboard-ops for remote changes.
metadata:
  version: "0.5.1"
  updated: "2026-12-29"
---

# 语义卡片图解

让读者一眼找到重点，顺着图看懂对象之间的关系。用户指定的样式、原稿和已有图组优先。

技能资源和新绘制的示例只用纯文本。用可编辑的 SVG 文字和几何图形，预览用 SVG 或内联 SVG 的离线 HTML。不放位图、截图、编码后的图片、外链图像、字体文件或其他二进制资源。

## 先确定改动范围

- **美化或匹配样式**：保留已有文案、对象、关系和状态，调整布局与视觉层级；需要删改文字或关系时先核对授权。
- **重组或从材料创作**：按读者要理解的问题组织内容，保留关键事实、条件与来源。用户要求一页、原文不变或局部调整时，把它作为设计约束。
- 已有图先看预览及本地源稿；线上对象的读取与基线导出交给 `$feishu-next:feishu-whiteboard-ops`。参考图可借用配色、组件和疏密，分类、编号和业务关系依据当前材料。
- 输入、读者和交付要求能从上下文推断时直接推进；只询问会改变设计的缺失信息。

## Router cooperation

This playbook can run directly. Consult `$feishu-next:feishu-workflow-router`
only for missing context, capability choices or requested composition,
without redispatching this active playbook. Follow the
[shared handoff rules](../feishu-workflow-router/references/playbook-handoff.md).
Local design and file generation need no CLI authentication. Before CLI business
calls, establish or reuse a matching `lark_execution` contract and preserve
`--profile '<profile>'` and `--as '<identity>'`. Revalidate changed target,
identity or scope; reuse is not blanket approval. Discover internal selectors;
do not ask an ordinary
user for a raw profile name or App ID. Return the design source, inspected preview, authorized scope
and unresolved issues to the caller or whiteboard-ops.

## 设计决策

先想清读者看完要做的判断，以及最可能看错的地方。对照正文，找出需要靠位置、大小或连线才能看清的关系。能从普通表格直接查到的明细可留在正文；用户指定要画时，保留所需明细，突出关键差异。允许改写时按[画板文案](references/board-copy.md)处理条件和证据。

- **先画关系**。通向不同结果的条件放在分岔处，共用要求跨过适用范围，回流标清触发条件和返回点。并列对象可以直接并排，别为了排满网格把例外画成下一步。按需查[版式模式](references/layout-patterns.md)。
- **决定第一眼看哪里**。沿用用户给的图组或指定风格。没有参考时，可用明快的主色突出关键节点或数字，也可用浅彩区分职责。重点和其余内容拉开面积、字重或明暗差距。用色随含义走，避免每张图都从左到右轮换一套颜色。配色和字号见[视觉规范](references/design-system.md)。
- **按材料取舍**。编号、图标、标签、底注、卡片和边框都可省略。有明确分组再加容器。图组保持同一对象的称呼和配色，允许每张图采用不同构图。原稿清楚时保留它的视觉重心。

## 制作与验收

已有可维护主稿时沿用。可直接写 SVG、自行组合几何元素，或选用 [board_svg.py](scripts/board_svg.py) 的测量、换行和绘图组件。首次用组件时读[绘图与预览](references/svg-workflow.md)。[八种合成示例](scripts/render_examples.py)按需参考，结合本次材料重新决定表达方式。用代码绘图时保留能复现交付稿的脚本，改图后同步源稿。

整图先扫一眼，最醒目的内容应该回答读者的问题。再沿一次正常情况和一个容易误判的情况走到结果，核对对象、前提、方向、例外、数字与来源。对照前后正文，去掉获准精简的重复内容。用户只要美化时逐项核对原文和关系。

按最终嵌入宽度再看一遍。将图内正文和旁边的文档正文比较；字太小先减少并列列数、重排长句或增高。检查最长标题、最窄列、标签、底注和下一行底色，修订后重新渲染。无法渲染时先交付源稿，说明未完成的检查，暂缓线上写回。

## 交付与飞书写回

仅要求设计时交付可编辑源稿和纯文本预览，需要时附一句读图说明。通过代码绘图时一并交付生成脚本。用户明确要求更新飞书时，才向 `$feishu-next:feishu-whiteboard-ops` 交接：

- 检查过的设计源与预览、目标文档/画板及有效上下文；
- 获准新增或替换的区域、应保留内容，以及未解决的问题。

whiteboard-ops 继续负责基线备份、合并/覆盖策略、dry-run、第三方转换工具检查和写后回读。飞书转换后核对显示与所需可编辑结构；接受的线上修订同步回设计源，保持后续修改有据可循。
