# DTC Calendar Excavator

对比不同品牌在独立站的促销档期，追溯活动日期、优惠和适用范围的证据。

**当前进度 · 按指南调研**

从 [Skill 入口](skills/marketing-calendar/SKILL.md) 开始。Agent 根据 [Wayback 取证指南](skills/marketing-calendar/references/wayback-guide.md) 选择可用的浏览器、HTTP 工具或临时脚本，查询并核对官网历史快照。取证无需安装项目的 Python 依赖或运行内置采集脚本。无法取得的证据须标明缺口。

[开发进度](PROGRESS.md) 记录尚待验证的环节。可用 [EcoFlow 历史样本](tests/ecoflow-us-2026-01.md) 复核页面发现情况。

## 计划的调研流程

1. 明确品牌与市场、时间范围、调研深度。
2. 从 Wayback Machine 保存的品牌官网页面取证。邮件可能含社群专享优惠，不用于补充官网日历。
3. 识别主促与子活动，按字段采纳官网数据。商品价格只取活动页明示值，不逐个 SKU 核价。
4. 按 [Milled 指南](skills/marketing-calendar/references/milled-guide.md) 核实营销邮件的目标市场，关联已确认的主活动和新品发布。
5. 用 [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) 检查结构，再按[跨记录校验指南](skills/marketing-calendar/references/validation-rules.md)核对关联、日期、商品、价格与覆盖缺口。离线报告生成待实现。

[结果示例](examples/result.json) 使用虚构数据，可配合[校验案例](tests/validation-cases.md)逐项复核。当前版本 `0.6.0-draft` 要求每个 L3 玩法提供 `periods`，所有秒杀报价提供 `round_id`。从 `0.5.0-draft` 迁移时按指南 Q225 核对来源并转换字段。

[甘特图交互原型](examples/report.html) 内嵌了上述示例。下载后用浏览器打开，点击活动条、新品名或阶段节点查看详情。右侧卡片底部列出关联邮件，点击顶部的邮件封数可直接跳转。选择 All emails 可查看全部正式邮件。示例中的网址使用虚构域名。正式模板和自动渲染仍待完成。

[EcoFlow 美国站 2026 年 1 月试排](examples/ecoflow-us-2026-01.html) 取自[六组历史样本](tests/ecoflow-us-2026-01.md)中的 6 份首页和 6 份活动页回放。点击活动名称可查看当时的活动页，商品行优先链接到样本中的官网商品页。页面内嵌的是本次试排用的数据，未执行全月独立调研或邮件采集。样本没有可核实的新品发布日期。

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
| [examples/](examples/) | JSON 示例与双时间轴 HTML 原型 |
| [tests/](tests/) | 预留测试素材、判断案例和校验测试 |

用户的调研结果建议保存到本地 `runs/`，与公开示例分开。仓库的许可协议待选定。
