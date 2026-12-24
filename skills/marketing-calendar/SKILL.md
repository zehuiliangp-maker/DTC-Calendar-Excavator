---
name: marketing-calendar
description: 调研品牌独立站历史营销日历，按目标市场和日期核对官网存档中的活动、新品发布与商品价格，关联 Milled 营销邮件。
---

# 品牌营销日历调研

**开发状态**　Agent 按指南取证与校验。使用 [render.py](scripts/render.py) 和[报告模板](assets/report-template.html)生成离线单文件报告。自动跨记录校验仍待实现。

## 先明确三项输入

1. 品牌与目标市场
2. 调研时间范围
3. 调研深度

## 调研流程

- 按 [Wayback 取证指南](references/wayback-guide.md) 查询并回放品牌官网快照。根据当前环境选用浏览器、HTTP 工具或临时脚本。无需安装项目依赖或运行仓库中的采集脚本。
- 核对市场、实际归档时间和页面内容。记录证据出处及缺口，区分查询失败与无存档。不得用邮件补充官网日历。
- 活动归并见 [活动识别规则](references/campaign-rules.md)。
- 逐字段遵循 [证据采纳规则](references/decision-rules.md)。商品价格只摘录活动页明示值，不逐个 SKU 核价或推算到手价。
- 官网场次确定后，按 [Milled 指南](references/milled-guide.md) 采集并关联邮件。每封只存入 `emails` 一次，指向至多一个 L1 和一个新品发布。官网与邮件覆盖情况分别写入 `coverage.wayback` 和 `coverage.milled`。未查邮件时仍写 `emails: []`，邮件覆盖状态用 `not_run`。
- 按 [JSON Schema](schemas/result.schema.json) 核对 `0.6.0-draft` 的结构，再执行[跨记录校验](references/validation-rules.md)。按[校验案例](../../tests/validation-cases.md)区分错误、警告与无法比较的项目。有 Error 时先回查来源并复核。
- 清除错误后，在本 Skill 目录运行 `python3 scripts/render.py /path/to/result.json`，将路径换成实际文件位置。渲染器按品牌名匹配[内置图标](assets/logos/)。有用户指定的 Logo 或需补充新品牌时，用 `--logo /path/to/logo.png` 传入用户提供或从该品牌官网取得的本地图片。无图标时页头使用品牌名首字。
- 核对页头品牌标识、时间轴、卡片、报价和邮件关联，交付同目录的 `result.json` 与 `report.html`。报告内嵌 Logo 和完整 JSON。
