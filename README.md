# your-brain v0.3

最小可运行的"黑盒大脑"——读你的 SOUL / USER / MEMORY / preferences / skills，
输出给任何 LLM 的指令。**LLM 是 body，这个目录是 brain。**

## 目录结构

```
your-brain/
├── SOUL.md                  ← 身份层（手写、几乎不变）
├── USER.md                  ← 用户画像（手写 + ingest 自动累积）  [v0.3 新]
├── MEMORY.md                ← 项目/环境笔记（手写 + ingest 自动累积）  [v0.3 改名]
├── preferences.yaml         ← 结构化授权 / hard rules / red lines
├── corrections.jsonl        ← 纠正日志（gitignore）
├── decide.py                ← CLI 入口
├── brain/                   ← 核心模块
│   ├── atomic.py            [v0.3 新] 崩溃安全写入
│   ├── locking.py           [v0.3 新] 跨平台文件锁
│   ├── store.py             [v0.3 新] entry-based USER/MEMORY 管理
│   ├── limits.py            [v0.3 新] 字符上限
│   ├── snapshot.py          [v0.3 新] frozen snapshot
│   ├── providers/           [v0.3 新] memory provider 抽象
│   │   ├── base.py
│   │   └── builtin.py       内置 USER.md + MEMORY.md
│   ├── ingest/              [v0.3 新] 从对话提取候选记忆
│   │   ├── extractor.py     调 auxiliary LLM（Anthropic / stub）
│   │   ├── apply.py         交互式 apply 候选
│   │   └── runner.py        CLI 入口
│   ├── adapters/            [v0.3 新] 跨 body 导出
│   │   ├── base.py
│   │   ├── raw_prompt.py    默认（v0.2 行为）
│   │   ├── hermes.py        写到 ~/.hermes/memories/
│   │   └── runner.py
│   ├── loader.py            v0.2 兼容 shim
│   ├── prompt.py            stateless prompt 组装
│   ├── skills.py            扫描 skills/
│   ├── security.py          prompt-injection 扫描
│   ├── env.py               环境提示
│   └── corrections.py       纠正日志
├── skills/                  ← 按场景激活的能力
│   ├── communication/
│   │   ├── email-reply/SKILL.md
│   │   └── casual-chat/SKILL.md
│   └── work/
│       └── code-review/SKILL.md
└── tests/test_brain.py      ← 30 个测试，0 外部依赖
```

## v0.3 相比 v0.2 的改动

从 hermes-agent 借鉴的 8 个机制：

| 机制 | 来源 | v0.3 实现 |
|---|---|---|
| Frozen snapshot | `tools/memory_tool.py:MemoryStore` | `brain/snapshot.py` |
| Entry-based memory（§ 分隔） | 同上 | `brain/store.py` |
| 字符上限 | 同上 | `brain/limits.py` |
| 文件锁（fcntl/msvcrt） | 同上 `_file_lock` | `brain/locking.py` |
| Atomic write | `utils.atomic_replace` | `brain/atomic.py` |
| 双层 sanitize（写入 + 注入） | `tools/memory_tool.py` + `prompt_builder.py` | `brain/security.py` 双调用 |
| Memory tool schema 思路 | `MEMORY_SCHEMA` description | `brain/ingest/extractor.py` |
| MemoryProvider 抽象 | `agent/memory_provider.py` | `brain/providers/base.py` |

v0.3 **不** 搬运 Hermes 的 agent runtime（kanban / tool calling / session db / curator）——
那些外包给 body（Hermes 自己 / Claude.ai / 任何 agent 平台）。

## 使用

### 安装

```bash
pip install pyyaml
# 可选（用真实 LLM 跑 ingest 时需要）：
pip install anthropic
```

### 日常使用（和 v0.2 兼容）

```bash
# 不激活 skill：用默认人格回应
python3 decide.py "帮我回这封邮件：..."

# 激活 skill
python3 decide.py --skill email-reply "..."
python3 decide.py --skill code-review "审 PR #42" --context "$(git diff main)"

# 看有哪些 skill
python3 decide.py list-skills
```

### v0.3 新：管理 USER.md / MEMORY.md

```bash
# 加条目
python3 decide.py user add "用户偏好中文回复"
python3 decide.py memory add "项目用 Python 3.11，virtualenv 在 .venv/"

# 列条目
python3 decide.py user list
python3 decide.py memory list

# 替换（按短唯一子串定位）
python3 decide.py user replace "中文" "用户偏好中文回复，技术问题中等长度"

# 删除
python3 decide.py memory remove "Python 3.11"
```

### v0.3 新：从对话自动累积记忆

```bash
# 把和 Claude 的对话保存成 dialogue.txt，然后：
python3 decide.py ingest --from dialogue.txt

# 它会：
# 1. 调 Claude Haiku 提取候选事实
# 2. 每条问你 y/n/s（接受/拒绝/跳过）
# 3. 接受的写进 USER.md 或 MEMORY.md

# 高置信度自动接受（≥ 0.9）
python3 decide.py ingest --from dialogue.txt --auto-accept 0.9

# 离线测试（不调 LLM，用 stub extractor）
python3 decide.py ingest --from dialogue.txt --dry-run
```

需要 `ANTHROPIC_API_KEY` 环境变量。

### v0.3 新：把 brain 同步到 Hermes

```bash
# 看会写什么（不实际写）
python3 decide.py export --target hermes --dry-run

# 真实写入 ~/.hermes/memories/{SOUL,USER,MEMORY}.md
# 写之前自动备份现有文件到 *.your-brain-backup.<ts>.bak
python3 decide.py export --target hermes
```

这之后跑 Hermes，它就用上你的 brain 了。

## 哲学：身体—大脑分离

- **Brain（这个目录）**：你拥有的、可携带的、跨厂商的决策层
- **Body（任何 LLM / agent 平台）**：执行 brain 指令的临时性生成能力

换 body 不动 brain；改 brain 不动 body。

## 路线图

- ✅ **v0.1**：persona/preferences/memory + 单文件 decide.py
- ✅ **v0.2**：模块化 + skills + security + corrections log
- ✅ **v0.3（当前）**：拆 USER/MEMORY + entry-based store + 文件锁 + ingest + adapter
- **v0.4**：retrieval 层——USER.md 大了之后按情境抽相关片段
- **v0.5**：个性化 reward model——用 corrections.jsonl 训 Bradley-Terry / DPO
- **v0.6**：LoRA 个性化 adapter——挂到任何开源基座

## 测试

```bash
python3 tests/test_brain.py
# 30/30 tests passed
```
