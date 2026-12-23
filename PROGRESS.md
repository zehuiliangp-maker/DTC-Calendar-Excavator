# DTC Calendar Excavator · 开发进度

**更新于 2026-12-23**　[活动识别](skills/marketing-calendar/references/campaign-rules.md) 与 [证据采纳](skills/marketing-calendar/references/decision-rules.md) 已记录 Q1–Q43。下一步设计 JSON Schema。采集、校验与报告生成尚未实现。

## 下次从这里继续

**优先任务 03 · 设计 [结果数据规范](skills/marketing-calendar/schemas/result.schema.json)。** 先读活动识别、证据采纳和[判断案例](tests/decision-cases.md)，再讨论字段和约束。现有 Schema 仅为占位。

- [x] Q1–Q16 规定活动场次、两条时间轴、主促内部 L2 与 L3 的划分。
- [x] Q17–Q24 规定日期确认、推定、证据缺口和条款版本冲突的处理方式。
- [x] Q25–Q43 规定官方英文名称、最高宣传折扣、活动页价格、玩法与门槛。共 61 个人工验收案例，F01–F22 覆盖本轮取舍。
- [ ] 讨论 JSON 的字段、类型、必填项目、缺失值表示、证据关联与版本。先用正反样例约束结果，再实现采集和渲染。

**下一项验收标准**　能在同一份样例中区分主活动、秒杀、类别优惠和新品发布，正确表达普通最低页面价与秒杀价、折扣冲突、未知字段和证据缺口。检查不应采纳的数据没有进入结果。

## 已确定的设计方向

- 启动时通过三个问题明确品牌与市场、时间范围、调研深度。
- 活动划分优先查官网活动条款，缺失时依次查官网 Banner、官网历史快照。保留可追溯的证据，不建 L4 营销触点。邮件可能含社群专属权益，不参与官网日历的划分或字段补充。
- 只保留品牌官方英文活动名，冲突时优先活动页主 Banner，仅有口号时保留官方口号。同期宣传折扣冲突则优先首页 Banner 并保留冲突，全期只记采纳后的最高宣传折扣。类别优惠归 L3。
- 只取官网活动页写明的价格。单机与套装分开，同一组合的非秒杀价取最低，秒杀价单列。不逐个 SKU 核价，不计算折后价或核查优惠叠加。
- Campaign Timeline 允许活动重叠，按 L1 主活动、L2 子活动、L3 营销玩法整理。官网明确延期另立场次，未明确延期则按同场最新有效条款更新并保留旧版。
- 结束日优先取条款、Banner 和可靠倒计时。仍缺结束日时用最后有效快照推定。两端都缺时展示首次到最后一次确认有效的推定区间，单独标注长间隔缺证，不因新活动上线截断旧活动。
- New Release Timeline 独立记录新品发布和已知节点。配套促销也进入 Campaign Timeline，关联两条记录，各用自己的档期。
- 用 `result.json` 向其他 Agent 交付数据。用同一份数据生成可离线浏览的单文件 `report.html`。

## 开发清单

| 顺序 | 工作与入口 | 当前状态 | 完成条件 |
| --- | --- | --- | --- |
| 00 | [仓库骨架](README.md) | 已完成 | 20 个初始文件已逐一核对，含目录占位文件 |
| 01 | [活动识别](skills/marketing-calendar/references/campaign-rules.md) | 规则文档已完成 | Q1–Q16 均有对应判断案例，功能验证另计 |
| 02 | [证据采纳](skills/marketing-calendar/references/decision-rules.md) | 规则文档已完成 | Q17–Q43 均有对应判断案例，功能验证另计 |
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | 已列出五组字段 | 定义类型、必填项和空值，能接受有效样例并拒绝错误样例 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) | 待实现 | 官网取证可追溯，区分未查到与访问失败。按 [Q43](skills/marketing-calendar/references/milled-guide.md) 排除邮件补录 |
| 05 | [校验与渲染](skills/marketing-calendar/scripts/) | 待实现 | 能检出日期和引用错误，离线 HTML 与 JSON 内容一致 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md) 与 [端到端测试](tests/) | 待集成 | 从需求确认跑到两份交付物，提供可复核的[示例](examples/)及测试结果 |

## 待定问题

| 关联任务 | 需要决定的事 |
| --- | --- |
| 03 | 哪些字段必须记录采纳理由？证据冲突时如何保留候选值？ |
| 05 | 新品只有节点、没有明确发布周期时，如何显示？ |
| 05–06 | 生成端能否依赖 Python？用户已给出信息时是否跳过相应提问？ |
| 发布前 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-23 | 记录 Q25–Q43 的[字段采纳规则](skills/marketing-calendar/references/decision-rules.md)，同步官网取证范围，更新 S08，新增 F01–F22 | 核对 19 项决定及 22 个新增案例，共 61 例。仅更新文档，未运行功能测试 | 03 · JSON Schema |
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
