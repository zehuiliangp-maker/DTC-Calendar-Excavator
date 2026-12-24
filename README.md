# DTC Calendar Excavator

按品牌、市场和日期还原独立站的历史促销档期、新品发布和邮件触达。每场活动都能追溯到官网存档，Milled 邮件用于核对触达时间和关联对象。

**当前版本为 `0.1.0-alpha.1`。** [Skill 入口](skills/marketing-calendar/SKILL.md)和执行指南已整合。已用虚构数据做[十个场景的模拟演练](tests/skill-walkthrough.md)。真实品牌采集仍待验收，自动校验脚本、HTML 模板与报告渲染脚本仍为占位文件。

## 开始一次调研

让支持本地文件和网页取证的 Agent 读取 [SKILL.md](skills/marketing-calendar/SKILL.md)。下面是一条完整的示例请求。

> 还原 Example Power 美国站 2026 年 1 月的营销日历，采用常规调研。

Example Power 为虚构品牌。换成目标品牌即可。提供品牌与市场、日期范围、调研深度，已提供的信息不必重复确认。常规调研优先看每日首尾和变化快照，深度调研查看相关页面的全部不同版本并保存收录邮件的长截图。

1. 先按 [Wayback 指南](skills/marketing-calendar/references/wayback-guide.md)查官网历史快照，按[活动识别](skills/marketing-calendar/references/campaign-rules.md)与[证据采纳](skills/marketing-calendar/references/decision-rules.md)规则核对两条时间轴、玩法和价格。
2. 再按 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)核实目标市场，独立匹配主促和新品。邮件不补写官网字段。
3. 按[结果规范](skills/marketing-calendar/schemas/result.schema.json)和[跨记录校验指南](skills/marketing-calendar/references/validation-rules.md)复核。可参考[虚构示例](examples/result.json)和[35 个校验案例](tests/validation-cases.md)。示例保留原规则标识 `Q1-Q225`，正式格式仍为 `0.6.0-draft`。
4. 逐个品牌和市场交付 `result.json`、离线 `report.html`，另提供含所引截图的完整 ZIP。当前模板尚未就绪时，先交付已验收的 JSON 和所引截图，标明 HTML 待补。必要校验未完成时不得将草稿作为正式结果。

## 遇到问题时查哪份指南

| 需要处理的工作 | 入口 |
| --- | --- |
| 确认输入、拆分任务、从中断处恢复 | [任务管理](skills/marketing-calendar/references/task-management.md) |
| 复用缓存、修订批次、合并和编号 | [数据管理](skills/marketing-calendar/references/data-management.md) |
| 确认环境能力、限流与访问失败 | [工具策略](skills/marketing-calendar/references/tool-strategy.md) |
| 抽查证据、打包、部分交付和归档 | [验收与交付](skills/marketing-calendar/references/delivery-guide.md) |
| 旧版任务能否继续、哪些步骤要重做 | [规则变更记录](skills/marketing-calendar/references/changelog.md) |

选择本地工作区保存 `runs/` 和 `cache/`，与公开仓库分开。正式交付不包含工作批次、重试记录及原始缓存。取证无需安装仓库 Python 依赖。详见[开发进度](PROGRESS.md)和[EcoFlow 旧版历史样本](tests/ecoflow-us-2026-01.md)。许可协议待选定。
