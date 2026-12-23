# DTC Calendar Excavator

对比不同品牌在独立站的促销档期，追溯活动日期、优惠和适用范围的证据。

**当前进度 · 规则设计**

仓库已记录活动识别、证据采纳和[人工验收案例](tests/decision-cases.md)，详见[开发进度](PROGRESS.md)。采集、校验与渲染功能尚未实现，示例文件仅用于说明结构。

## 计划的调研流程

1. 明确品牌与市场、时间范围、调研深度。
2. 从 Wayback Machine 保存的品牌官网页面取证。邮件可能含社群专享优惠，不用于补充官网日历。
3. 识别主促与子活动，按字段采纳官网数据。商品价格只取活动页明示值，不逐个 SKU 核价。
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
