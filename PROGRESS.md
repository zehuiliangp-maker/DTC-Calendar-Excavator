# DTC Calendar Excavator · 开发进度

**更新于 2026-12-23**　[活动识别规则](skills/marketing-calendar/references/campaign-rules.md) 已记录 Q1–Q16，下一步是逐字段的证据采纳规则。采集、校验与报告生成功能尚未实现。

## 下次从这里继续

**优先任务 02 · 证据采纳。** 先看 [证据采纳规则](skills/marketing-calendar/references/decision-rules.md) 和 [判断案例](tests/decision-cases.md)。已确认的活动划分和价格分类沿用 Q1–Q16。

- [x] 完成任务 01 的规则文档，覆盖独立场次、双时间轴、主促内部 L2 与 L3 的区分。
- [x] 整理 29 个人工验收案例。S04–S12 覆盖 Q10–Q16，包含三种商品折扣码场景和每日轮换的例外。
- [ ] 确定缺少结束日、起止日均缺及来源冲突时的处理方式，区分观察日期与推定边界。

**下一项验收标准**　为各关键字段写明可采纳的证据、冲突时如何取舍、证据不足时保留什么。用只有相邻快照、来源互相矛盾等案例检查预期结果及理由。

## 已确定的设计方向

- 启动时通过三个问题明确品牌与市场、时间范围、调研深度。
- 活动划分优先查官网活动条款，缺失时依次查官网 Banner、官网历史快照。Milled 邮件不参与活动划分。保留可追溯的证据，不建 L4 营销触点。
- Campaign Timeline 允许活动重叠，按 L1 主活动、L2 子活动、L3 营销玩法整理。明确延期另立场次，仅修改截止日期则保留同一场及其版本。
- New Release Timeline 独立记录新品发布和已知节点。配套促销也进入 Campaign Timeline，关联两条记录，各用自己的档期。
- 用 `result.json` 向其他 Agent 交付数据。用同一份数据生成可离线浏览的单文件 `report.html`。

## 开发清单

| 顺序 | 工作与入口 | 当前状态 | 完成条件 |
| --- | --- | --- | --- |
| 00 | [仓库骨架](README.md) | 已完成 | 20 个初始文件已逐一核对，含目录占位文件 |
| 01 | [活动识别](skills/marketing-calendar/references/campaign-rules.md) | 规则文档已完成 | Q1–Q16 均有对应判断案例，功能验证另计 |
| 02 | [证据采纳](skills/marketing-calendar/references/decision-rules.md) | 已明确划分活动的证据顺序 | 补充字段冲突、起止均缺、截止日推断规则及案例 |
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | 已列出五组字段 | 定义类型、必填项和空值，能接受有效样例并拒绝错误样例 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) 与 [邮件](skills/marketing-calendar/references/milled-guide.md) | 待实现 | 官网取证可追溯，区分未查到与访问失败。邮件用途另定，不参与活动划分 |
| 05 | [校验与渲染](skills/marketing-calendar/scripts/) | 待实现 | 能检出日期和引用错误，离线 HTML 与 JSON 内容一致 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md) 与 [端到端测试](tests/) | 待集成 | 从需求确认跑到两份交付物，提供可复核的[示例](examples/)及测试结果 |

## 待定问题

| 关联任务 | 需要决定的事 |
| --- | --- |
| 02 | 缺少结束日时如何推定？起止均缺时是否沿用首次上线快照推定开始日？ |
| 03 | 哪些字段必须记录采纳理由？证据冲突时如何保留候选值？ |
| 04 | 邮件是否保留用于活动划分以外的分析？ |
| 05 | 新品只有节点、没有明确发布周期时，如何显示？ |
| 05–06 | 生成端能否依赖 Python？用户已给出信息时是否跳过相应提问？ |
| 发布前 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-23 | 将 Q10–Q16 写入[活动识别规则](skills/marketing-calendar/references/campaign-rules.md)，增加 [S04–S12](tests/decision-cases.md) | 核对 9 个新增案例的层级和计数，保留原有 20 例。仅更新文档，未运行功能测试 | 02 · 证据采纳 |
| 2026-12-23 | 收窄 L2 范围，补充 S01–S03 三个[判断案例](tests/decision-cases.md) | 核对 3 个对照案例的层级和计数，保留原有 17 例。Q10–Q16 待定，未运行功能测试 | 01 · 确认商品特价边界 |
| 2026-12-23 | 确认 Q1–Q9，更新[活动识别规则](skills/marketing-calendar/references/campaign-rules.md)和[判断案例](tests/decision-cases.md) | 已检查 17 个案例对 9 项决定的覆盖，交叉复核 5 个场景。两端均缺时保留观察日期，推定方法待定。本轮未运行功能测试 | 01 · L2 与 L3 分界 |
| 2026-12-23 | 新增 [AGENTS.md](AGENTS.md)，约定每轮开发前读取本页、结束时同步更新并一同提交 | 已核对读写、提交、需求确认与验收规则及双向链接。本轮仅修改文档 | 01 · 活动识别 |
| 2026-12-23 | 建立开发进度记录，核对 [初始目录提交](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/commit/3650f3257cf059638e5159b208437c6e2700a63a) | 目录结构已核对。规则和脚本仍是占位内容，尚无功能测试结果 | 01 · 活动识别 |

## 每轮如何更新

1. **开始前**　读本页顶部和关联文件，对照最近提交，确认本轮范围。
2. **结束前**　同步修改顶部的下一步、清单状态和待定问题。已确认的业务规则写入对应规则文件。
3. **提交时**　在工作记录顶部加一行，写明日期、变更、验证结果和下一步。未验证的部分如实标注。进度与相关改动一起提交。
