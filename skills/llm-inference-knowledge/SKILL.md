---
name: llm-inference-knowledge
description: "Capture user-provided LLM inference answers as versioned local knowledge cards and retrieve matching cards before answering later inference questions."
---

# LLM 推理知识沉淀

这个技能用于沉淀和复用 LLM 推理领域的问答知识。它适用于模型服务、推理引擎、KV Cache、量化、并行、图编译、算子、性能、精度、部署和故障排查等问题。

## 先检索再回答

每次处理 LLM 推理问题时，先用 `scripts/card_store.py search` 检索本地卡片。检索词包含用户问题中的模型、框架、硬件、版本、症状和关键动作。

```text
python <skill-dir>/scripts/card_store.py search --query "<问题关键词>" --limit 5
```

- 找到一张直接覆盖问题且适用条件匹配的卡片时，优先依据卡片回答，不再次联网查找或重复推理。
- 回答中标明使用的卡片 ID 和修订号。只使用卡片正文明确支持的结论。
- 卡片条件缺失、与当前环境冲突、卡片之间存在矛盾，或用户明确要求最新信息和重新验证时，说明缺口后再查证。
- 没有匹配卡片时按正常方式回答，并等待用户把问题和答案发回后沉淀。

## 识别沉淀请求

当用户发送一组问题和答案、粘贴上一轮回答，或明确说“沉淀”“记录”“做成知识卡片”时，进入沉淀流程。可以从对话历史中取得问题和答案，不要求用户重复粘贴。

1. 保留原始问题和答案的含义，提炼可复用的结论、适用条件、验证依据、限制和排查动作。
2. 不把没有出现在原答案中的事实补进卡片。无法确认的内容标成 `user-provided` 或 `hypothesis`。
3. 先检索相近卡片。相同主题的新答案更新原卡片并递增修订号，明显不同的主题新建卡片。发生冲突时保留两张卡片并标注冲突，不静默覆盖。
4. 写入成功后返回卡片 ID、修订号、标题和保存位置。

推荐使用 JSON 输入，避免长答案在命令行中被转义。

```text
python <skill-dir>/scripts/card_store.py capture --input <temporary-json-file>
```

输入字段和卡片格式见 [references/card-schema.md](references/card-schema.md)。脚本默认把卡片写入 `D:\昇腾计算\01新手材料\knowledge`，也可以用 `--root` 指定其他目录，或设置 `LLM_INFERENCE_KNOWLEDGE_ROOT` 环境变量。

## 与其他工具配合

这是一个 Codex skill 包，`SKILL.md` 的自动发现和隐式调用由 Codex 负责。卡片文件和 `scripts/card_store.py` 使用普通 Markdown、JSON 和 Python 标准库，其他 AI 编程工具也可以直接读取和检索同一目录。

- 支持 Codex skill 的宿主可以直接安装这个目录并自动调用。
- 不支持 Codex skill 的工具可以读取 `knowledge/*.md`，或调用 `card_store.py search`、`show`、`capture` 和 `list`。
- 其他工具不会自动获得 Codex 的技能触发机制，需要在它们的规则或提示词中加入“先检索知识卡片，再回答”的约定。

## 卡片维护

- 卡片只保存经过用户提供或明确验证的内容，不保存凭据、令牌、私有地址、个人路径和内部机器标识。
- 用户提出更正、补充证据或新环境条件时，更新适用条件和限制，并递增 `revision`。
- 用户要求删除时删除对应卡片文件，并在回复中说明已删除的 ID。用户要求导出或同步时，按其指定的 Git 工作树执行，默认不自动推送远端。
- 卡片检索结果只是可复用的依据。回答仍需检查当前问题的环境条件是否满足卡片条件。

## 工具入口

- `search` 根据问题关键词返回排序后的卡片摘要。
- `show` 读取一张卡片的完整正文。
- `capture` 创建或更新卡片。
- `list` 列出当前卡片。

详细字段、修订规则和示例见 [references/card-schema.md](references/card-schema.md)。

