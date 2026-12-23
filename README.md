# DTC Calendar Excavator

对比不同品牌在独立站的促销档期，追溯活动日期、优惠和适用范围的证据。

**当前进度 · 目录骨架**

本仓库已预留 Skill、数据规范、脚本、报告模板和测试文件。采集、校验与渲染功能尚未实现，示例文件仅用于说明结构。

## 计划的调研流程

1. 明确品牌与市场、时间范围、调研深度。
2. 从 Wayback Machine 的官网快照和 Milled 的品牌邮件中提取证据。
3. 识别主促与子活动，逐字段判断日期和优惠，记录采纳理由及证据缺口。
4. 校验 `result.json`，从同一份数据生成可离线阅读的 `report.html`。

## 优先完善的三份文件

| 文件 | 要解决的问题 |
| --- | --- |
| [活动识别规则](skills/marketing-calendar/references/campaign-rules.md) | 哪些记录应合并，哪些活动要单列？ |
| [证据采纳规则](skills/marketing-calendar/references/decision-rules.md) | 不同证据支持哪些字段，发生冲突如何处理？ |
| [结果数据规范](skills/marketing-calendar/schemas/result.schema.json) | 下游 Agent 可以读取哪些数据，如何追溯依据？ |

## 仓库导航

| 目录 | 用途 |
| --- | --- |
| [skills/marketing-calendar/](skills/marketing-calendar/) | Skill 入口、调研规则、数据规范、脚本和模板 |
| [examples/](examples/) | 预留 JSON 与 HTML 示例 |
| [tests/](tests/) | 预留测试素材、判断案例和校验测试 |

用户的调研结果建议保存到本地 `runs/`，与公开示例分开。仓库的许可协议待选定。
