---
name: feishu-whiteboard-semantic-cards
description: Use when creating or restyling Feishu/Lark whiteboards with editable SVG and light, information-rich layouts (语义卡片图解、操作指引、产品全景、分层架构、泳道、对照矩阵、阶段路线、计算说明). Includes copy guidance and text-only examples. Use feishu-whiteboard-ops for remote changes.
metadata:
  version: "0.4.1"
  updated: "2026-12-27"
---

# 语义卡片图解

让读者先看清分区和主线，再找到动作、条件、示例和例外。默认用浅色分区、白色卡片、深色文字和局部强调。用户指定的样式和已有图组优先。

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

- **先确定读者的问题**。允许改写时参考 [画板文案](references/board-copy.md)，从材料提取对象、动作、判断依据和例外。标题写读者的问题或有依据的结论。示例的教学说明留在图外。
- **按关系选版式**。参考 [版式模式](references/layout-patterns.md)。可任选的服务并列，前一步产出交给下一步时才画箭头。查归属用分层图，追一次请求用产品全景，比较时让同一行回答同一个问题。
- **把颜色用在合适的层级**。新画或统一风格时读 [视觉规范](references/design-system.md)。浅底圈出一组，白卡承载细节，短色条、编号和标签标记重点。实色栏留给核心模块或矩阵列头。同一组图的颜色、编号和状态含义保持一致。
- **靠对齐提高信息密度**。卡片标题写对象或动作，正文交代条件和做法，例子或产出放在卡底分隔线下。同排按最长内容对齐正文和底注。按实际显示宽度定列数，窄处先重排。用户要求一页或保留原文时，调整布局和高度，保留关键信息。
- **按需要补充导航**。跨图共用的阶段或分类可做导航条。标签解释状态、来源或适用范围，避免重复标题。只有能帮助识别对象的图标才保留，并配文字。

## 制作与验收

有 `.drawio` 或其他可维护主稿时继续使用。需要 SVG 时，可用 [board_svg.py](scripts/board_svg.py) 的标准库组件，也可按任务生成合适的绘图代码。首次使用组件时读 [绘图与预览](references/svg-workflow.md)，其中提供可执行的起步示例、输出路径设置和可选离线渲染方法。

用实际输入生成源稿。[八种合成示例](scripts/render_examples.py) 展示原材料、选择理由、绘图代码和验收问题。先阅读最接近的案例，需要视觉参考时在任务目录按需生成 [纯文本预览](references/svg-workflow.md#按需查看八种示例)。复用排版方法，按实际内容重算列宽、行高和连线。保留生成脚本。

预览检查两个尺度。整图看主线、顺序、箭头和反馈路径。在预期文档宽度下检查最长标题、最窄列和最长底注。逐格确认文字与标签在所属容器内，未被相邻色块遮住，检查中英文断行和可辨性。只检查文字之间的重叠会漏掉被下一行背景盖住的字。修订后重新渲染。

再与输入核对关键对象、关系、数字、条件和来源。纯美化核对文案与关系保留，重组核对概括后的事实。发现问题回到源稿修订；无法渲染时交付源稿并集中说明未完成视觉检查，先不进入线上写回。

## 交付与飞书写回

仅要求设计时交付可编辑源稿和纯文本预览，需要时附一句读图说明。通过代码绘图时一并交付生成脚本。用户明确要求更新飞书时，才向 `$feishu-next:feishu-whiteboard-ops` 交接：

- 检查过的设计源与预览、目标文档/画板及有效上下文；
- 获准新增或替换的区域、应保留内容，以及未解决的问题。

whiteboard-ops 继续负责基线备份、合并/覆盖策略、dry-run、第三方转换工具检查和写后回读。飞书转换后核对显示与所需可编辑结构；接受的线上修订同步回设计源，保持后续修改有据可循。
