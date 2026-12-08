---
name: feishu-doc-version-manage
description: "Use when creating, listing, or deleting named versions of a Feishu/Lark Docx or Sheet, or looking up version metadata (命名版本、版本信息、编辑前留版). Calls the Drive v1 /versions API through lark-cli api."
metadata:
  version: "0.1.0"
  updated: "2026-12-08"
---

# 飞书云文档版本

使用 `lark-cli api <method> <path>` 调用飞书 Drive v1 的 `/versions`。为飞书文档（`docx`）或电子表格（`sheet`）创建、列出和删除命名版本，并查询版本信息。用户说“看版本”且用途不明确时，先确认要查的是已保存的命名版本。

## Router cooperation

Run this playbook directly. Consult `$feishu-next:feishu-workflow-router`
for missing execution context or a requested cross-skill step. Establish or reuse
verified `lark_execution` contract before business calls without redispatching this active
playbook. Revalidate changes to the target, profile, identity or write authority
under [the shared handoff rules](../feishu-workflow-router/references/playbook-handoff.md),
including “reuse is not blanket approval”. Preserve `--profile '<profile>'` and
`--as '<identity>'` on each call. Follow the Router's discovery rule “do not ask an ordinary
user for a raw profile name or App ID”. Return verified version information and
unresolved results to the caller.

## 定位源文档

- `/docx/` 和 `/sheets/` 链接可识别源文档的 token 和类型。只有裸 token 时，从调用方已核实的类型或官方资源识别结果取得 `obj_type`。
- Wiki 链接或对象有歧义时，读 `lark-drive` 的 `+inspect` 参考，取 `drive +inspect` 的 `data.token` 和 `data.type`。底层对象确认为 `docx` 或 `sheet` 后再调用；写前核对源文档标题或链接。
- 按 [版本请求参考](references/version-requests.md) 构造 `lark-cli api` 调用。查询版本信息或删除时，用同一源文档返回的 `version` 字符串作 `version_id`。标题重复时列出创建时间和版本 ID，等用户选定。

## 执行与回读

1. **查询版本信息**。按版本 ID 查询标题、创建时间和状态。按标题查找或盘点时分页列出版本，交付全量清单前核实已到末页。
2. **创建**。确认源文档、版本标题和创建授权，预览 `POST` 请求。用户委托命名时，在预览中展示拟定的标题。收到回执后使用返回的 `version` 查询版本信息，核对 `parent_token`、`parent_type`、`version` 和 `name`。已获授权的“留版后编辑”任务用这次回读作为编辑的前置证据，正文编辑交给对应领域工作流。
3. **删除**。先获取版本信息，向用户展示源文档、版本标题和确切 `version_id`。用户明确授权删除该版本后，用已预览的 `DELETE` 参数执行。回读同一版本，核实服务端明确报告已进入回收站、已删除，或返回版本不存在 `1068403`。源文档不存在、权限错误或仅在首页找不到均无法确认结果。
4. **写入结果不明**。先回读。创建时按源文档、标题、调用时间范围及可见创建者定位候选，名称相同不足以认定本次创建成功。删除时按原 `version_id` 回读。证据不足时报告待核实状态，暂停重试及依赖该结果的后续操作。

交付源文档及类型、版本标题、版本 ID 和服务端状态。查询附分页完成情况，写入附回执与回读证据。保留运行时给出的权限缺口或错误码，帮助后续从原目标继续。
