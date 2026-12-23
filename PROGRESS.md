# DTC Calendar Excavator · 开发进度

**更新于 2026-12-23**　已记录 [活动识别规则 Q1–Q16](skills/marketing-calendar/references/campaign-rules.md) 与 [档期证据采纳规则 Q17–Q24](skills/marketing-calendar/references/decision-rules.md)。采集、校验与报告生成尚未实现。

## 下次从这里继续

**优先任务 02 · 补充非日期字段的证据采纳规则。** 先看 [证据采纳规则](skills/marketing-calendar/references/decision-rules.md) 和 [判断案例](tests/decision-cases.md)。日期部分已确认，下一步讨论活动名称、最高宣传折扣、具体产品价格和参与条件发生冲突时的优先级。

- [x] Q1–Q16 已覆盖独立场次、两条时间轴及 L2 与 L3 的区分。
- [x] Q17–Q24 已覆盖缺失日期、快照间隔、重叠活动、条款冲突与明确延期。
- [x] 共 39 个人工验收案例。C03 已按 Q20 更新，D01–D10 补充日期与版本冲突。
- [ ] 按字段确认其余证据优先级，补充对应的取舍案例，再衔接任务 03 的数据结构设计。

**下一项验收标准**　逐项写出可比较的证据范围、采纳优先级和冲突时的保留内容。用具体案例区分最高宣传折扣与单品实际优惠、普通价与会员价。

## 已确定的设计方向

- 启动时通过三个问题明确品牌与市场、时间范围、调研深度。
- 活动划分优先查官网活动条款，缺失时依次查官网 Banner、官网历史快照。Milled 邮件不参与活动划分。保留可追溯的证据，不建 L4 营销触点。
- Campaign Timeline 允许活动重叠，按 L1 主活动、L2 子活动、L3 营销玩法整理。官网明确延期另立场次，未明确延期则按同场最新有效条款更新并保留旧版。
- 结束日优先取条款、Banner 和可靠倒计时。仍缺结束日时用最后有效快照推定。两端都缺时展示首次到最后一次确认有效的推定区间，单独标注长间隔缺证，不因新活动上线截断旧活动。
- New Release Timeline 独立记录新品发布和已知节点。配套促销也进入 Campaign Timeline，关联两条记录，各用自己的档期。
- 用 `result.json` 向其他 Agent 交付数据。用同一份数据生成可离线浏览的单文件 `report.html`。

## 开发清单

| 顺序 | 工作与入口 | 当前状态 | 完成条件 |
| --- | --- | --- | --- |
| 00 | [仓库骨架](README.md) | 已完成 | 20 个初始文件已逐一核对，含目录占位文件 |
| 01 | [活动识别](skills/marketing-calendar/references/campaign-rules.md) | 规则文档已完成 | Q1–Q16 均有对应判断案例，功能验证另计 |
| 02 | [证据采纳](skills/marketing-calendar/references/decision-rules.md) | 日期部分已记录并核对 | 补齐非日期字段的取舍规则与案例 |
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | 已列出五组字段 | 定义类型、必填项和空值，能接受有效样例并拒绝错误样例 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) 与 [邮件](skills/marketing-calendar/references/milled-guide.md) | 待实现 | 官网取证可追溯，区分未查到与访问失败。邮件用途另定，不参与活动划分 |
| 05 | [校验与渲染](skills/marketing-calendar/scripts/) | 待实现 | 能检出日期和引用错误，离线 HTML 与 JSON 内容一致 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md) 与 [端到端测试](tests/) | 待集成 | 从需求确认跑到两份交付物，提供可复核的[示例](examples/)及测试结果 |

## 待定问题

| 关联任务 | 需要决定的事 |
| --- | --- |
| 02 | 活动名、宣传折扣、单品价格和参与条件分别优先采纳哪些证据？ |
| 03 | 哪些字段必须记录采纳理由？证据冲突时如何保留候选值？ |
| 04 | 邮件是否保留用于活动划分以外的分析？ |
| 05 | 新品只有节点、没有明确发布周期时，如何显示？ |
| 05–06 | 生成端能否依赖 Python？用户已给出信息时是否跳过相应提问？ |
| 发布前 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-23 | 将 Q17–Q24 写入[证据采纳规则](skills/marketing-calendar/references/decision-rules.md)，同步活动规则、C03 及 D01–D10 | 核对日期推定、缺证标记、版本与延期案例，共 39 个文档案例。未运行功能测试 | 02 · 非日期字段的采纳优先级 |
| 2026-12-23 | 将 Q10–Q16 写入[活动识别规则](skills/marketing-calendar/references/campaign-rules.md)，增加 [S04–S12](tests/decision-cases.md) | 核对 9 个新增案例的层级和计数，保留原有 20 例。仅更新文档，未运行功能测试 | 02 · 证据采纳 |
| 2026-12-23 | 收窄 L2 范围，补充 S01–S03 三个[判断案例](tests/decision-cases.md) | 核对 3 个对照案例的层级和计数，保留原有 17 例。Q10–Q16 待定，未运行功能测试 | 01 · 确认商品特价边界 |
| 2026-12-23 | 确认 Q1–Q9，更新[活动识别规则](skills/marketing-calendar/references/campaign-rules.md)和[判断案例](tests/decision-cases.md) | 已检查 17 个案例对 9 项决定的覆盖，交叉复核 5 个场景。两端均缺时保留观察日期，推定方法待定。本轮未运行功能测试 | 01 · L2 与 L3 分界 |
| 2026-12-23 | 新增 [AGENTS.md](AGENTS.md)，约定每轮开发前读取本页、结束时同步更新并一同提交 | 已核对读写、提交、需求确认与验收规则及双向链接。本轮仅修改文档 | 01 · 活动识别 |
| 2026-12-23 | 建立开发进度记录，核对 [初始目录提交](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/commit/3650f3257cf059638e5159b208437c6e2700a63a) | 目录结构已核对。规则和脚本仍是占位内容，尚无功能测试结果 | 01 · 活动识别 |

## 每轮如何更新

1. **开始前**　读本页顶部和关联文件，对照最近提交，确认本轮范围。
2. **结束前**　同步修改顶部的下一步、清单状态和待定问题。已确认的业务规则写入对应规则文件。
3. **提交时**　在工作记录顶部加一行，写明日期、变更、验证结果和下一步。未验证的部分如实标注。进度与相关改动一起提交。
