# 知识卡片格式

每张卡片是 `cards/<id>.md`。文件使用 YAML frontmatter 和 Markdown 正文，正文是后续回答的主要依据。

## Frontmatter

```yaml
---
id: llm-kv-cache-prefix-cache-7b12a9c1
title: KV Cache 前缀缓存命中条件
topic: kv-cache
tags: [kv-cache, prefix-cache, serving]
created_at: 2026-01-01T00:00:00Z
updated_at: 2026-01-01T00:00:00Z
revision: 1
confidence: user-provided
source_type: user-provided-answer
source_locator: conversation
status: active
supersedes: []
---
```

字段含义如下。

- `id` 是稳定标识，只使用小写字母、数字和连字符。
- `title` 是可读标题。
- `topic` 是一个简短主题名。
- `tags` 用于检索。
- `created_at` 和 `updated_at` 使用 UTC ISO 8601 时间。
- `revision` 从 1 开始。实质修改递增 1。
- `confidence` 使用 `verified`、`user-provided` 或 `hypothesis`。
- `source_type` 使用 `user-provided-answer`、`experiment`、`documentation` 或 `code-inspection`。
- `source_locator` 记录来源的可读定位，例如 `conversation`、文档 URL、仓库和提交号。没有定位时使用 `conversation`。
- `status` 使用 `active` 或 `superseded`。
- `supersedes` 列出被当前卡片取代的卡片 ID。

## 正文结构

```markdown
# 标题

## 原始问题

用户的问题原文或准确摘要。

## 核心结论

可以直接复用的答案。每条结论都要受适用条件约束。

## 适用条件

- 硬件
- 软件和版本
- 模型或任务形态
- 输入形状、并行配置或部署拓扑

## 验证依据

实验、日志、源码位置、文档或用户明确提供的依据。未知项写明未知。

## 限制与失败模式

列出不能外推的场景、已知冲突和常见误用。

## 可执行步骤

按顺序列出复现、检查、修复或验证动作。
```

## 检索和更新规则

检索时先读取摘要，再用 `show` 读取完整正文。环境条件不匹配的卡片不能作为直接结论。

相同主题的新证据使用原卡片 ID 更新并递增 `revision`。结论相互冲突时创建新卡片，旧卡片保持 `active`，并在新卡片的限制中写明冲突来源和适用范围。只有用户明确确认旧结论失效时才把旧卡片设为 `superseded`。

卡片正文不得包含密钥、访问令牌、私有网络地址、个人绝对路径、机器名或未脱敏的内部标识。

