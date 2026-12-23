---
name: marketing-calendar
description: 品牌独立站营销日历调研 Skill 的目录骨架。当前仅用于讨论调研流程和文件分工，尚未实现实际调研。
---

# 品牌营销日历调研

**开发状态**　已记录业务规则，采集、校验与报告生成尚未实现。

## 待定义的三项输入

1. 品牌与目标市场
2. 调研时间范围
3. 调研深度

## 待完善的调研环节

- 从 [Wayback Machine](references/wayback-guide.md) 的品牌官网快照取证。不得用邮件补充官网日历。
- 活动归并见 [活动识别规则](references/campaign-rules.md)。
- 逐字段遵循 [证据采纳规则](references/decision-rules.md)。商品价格只摘录活动页明示值，不逐个 SKU 核价或推算到手价。
- 输出结构见 [JSON Schema](schemas/result.schema.json)，报告样式见 [HTML 模板](assets/report-template.html)。
