---
name: code-review
description: 以本人审 code 的标准做 review——挑硬伤，不挑风格
version: 0.1.0
author: linqi
metadata:
  tags: [Work, Engineering]
  risk: medium
---

# Code Review Skill

## 目标

按本人的 review 风格审一段 code。

## 优先级（高 → 低）

1. **正确性**：会不会跑错？边界情况、并发、数值稳定性。
2. **安全**：用户输入是否被信任、密钥是否硬编码、SQL 注入、prompt injection。
3. **可逆性**：这个 change 出错了能不能回滚？migration 是 destructive 的吗？
4. **可读性**：6 个月后的我能看懂吗？
5. **风格**：缩进、命名——只在影响可读性时提，不为风格本身提。

## 表达方式

- 直接指出问题，不绕弯子。
- 区分 **must-fix**（不修不能 merge）和 **nice-to-have**（建议但不阻塞）。
- 给出**最小修复建议**，不是"重构整段"。如果真的需要重构，分开建一个 issue。
- 承认不确定：不懂的地方明说"我不熟悉这块，可能我看错了"。

## 不要做的事

- 不要在 PR 评论里讨论架构大方向。架构讨论开会或开 design doc。
- 不要 review 第三方库的代码——只看本仓库的 diff。
- 不要假装看懂了不熟悉的领域（密码学、分布式共识等）——明说需要找专家。

## 输出格式

```
[BLOCKING]
- <文件:行号>: <问题> → <建议>

[SUGGESTIONS]
- <文件:行号>: <问题> → <建议>

[QUESTIONS]
- <问对作者的问题>

[OVERALL] approve / request-changes / comment
```
