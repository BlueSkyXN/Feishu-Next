# 文档版本请求与回读

先看 `lark-cli api --help`。四项文档版本操作均通过 `lark-cli api <method> <path>` 调用，沿用已核实的 `--profile` 和 `--as`。

## 请求参数

路径前缀为 `/open-apis/drive/v1/files/<file_token>/versions`。

| 操作 | 方法与路径后缀 | 必填参数 | 官方说明 |
| --- | --- | --- | --- |
| 列表 | `GET` | query `obj_type`、`page_size`（最大 100） | [获取文档版本列表](https://open.feishu.cn/document/server-docs/docs/drive-v1/file-version/list) |
| 查询版本信息 | `GET /<version_id>` | query `obj_type` | [获取文档版本信息](https://open.feishu.cn/document/server-docs/docs/drive-v1/file-version/get) |
| 创建 | `POST` | body `obj_type`、`name`（最多 1024 个 Unicode 码点） | [创建文档版本](https://open.feishu.cn/document/server-docs/docs/drive-v1/file-version/create) |
| 删除 | `DELETE /<version_id>` | query `obj_type` | [删除文档版本](https://open.feishu.cn/document/server-docs/docs/drive-v1/file-version/delete) |

读接口允许「查看文档版本」或「查看、创建、删除文档版本」任一权限，写接口要求后者。按实际响应区分应用 scope、用户 OAuth scope 和源文档访问权限，用返回的 `missing_scopes` 确定需要补的 scope。[文档版本概述](https://open.feishu.cn/document/server-docs/docs/drive-v1/file-version/overview)

## CLI 请求模板

以下使用 `docx` 示范，电子表格用 `sheet`。把占位值替换为已核对的定位信息。动态标题和分页游标用 JSON 编码后传入，保持内容原样。

```bash
lark-cli --profile '<profile>' api GET '/open-apis/drive/v1/files/<file_token>/versions' \
  --as '<identity>' --params '{"obj_type":"docx","page_size":20}' --format json

lark-cli --profile '<profile>' api GET '/open-apis/drive/v1/files/<file_token>/versions/<version_id>' \
  --as '<identity>' --params '{"obj_type":"docx"}' --format json

lark-cli --profile '<profile>' api POST '/open-apis/drive/v1/files/<file_token>/versions' \
  --as '<identity>' --data '{"obj_type":"docx","name":"编辑前留版"}' --format json --dry-run

lark-cli --profile '<profile>' api DELETE '/open-apis/drive/v1/files/<file_token>/versions/<version_id>' \
  --as '<identity>' --params '{"obj_type":"docx"}' --format json --dry-run
```

通用 `api` 只提供通用风险提示。核对预览的方法、路径和参数并取得对应写入授权后，使用相同参数去掉 `--dry-run`。删除前确认用户授权的是该源文档下的确切版本。

## 响应与分页

- 按 CLI 的 JSON 信封检查退出码和 `ok`。列表元素在 `data.items`。创建和查询版本信息时，`data` 包含 `version`、`name`、`parent_token`、`parent_type`、`create_time` 和 `status` 等字段。`version` 原样填入后续路径的 `version_id`。
- 第一页省略 `page_token`。需要继续且 `data.has_more=true` 时，在下一次查询参数中加入本次 `data.page_token`。需要全量时读到 `has_more=false`。游标缺失、重复或续页失败时交代已取页数和未完成范围。
- 删除的成功回执可以只有空 `data`。通过版本信息接口回读状态。删除后默认进入版本回收站，保留 30 天。返回示例中也有数字形式的 `status`，保留服务端原值，只在明确含义时解释状态。[文档版本概述](https://open.feishu.cn/document/server-docs/docs/drive-v1/file-version/overview)
