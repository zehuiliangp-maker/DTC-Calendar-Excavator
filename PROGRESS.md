# DTC Calendar Excavator · 开发进度

**更新于 2026-12-23**　[Skill](skills/marketing-calendar/SKILL.md) 按 [Wayback 取证指南](skills/marketing-calendar/references/wayback-guide.md) 自主取证。已移除 Wayback 和 Milled 的采集脚本占位文件。官网日历仍按 Q43 排除邮件补录。自动校验与报告生成待实现。

## 下次从这里继续

**任务 04 · 验证按指南取证的效果**　以 EcoFlow 美国站 2026 年 1 月为例，独立查找活动页，再与[六组历史样本](tests/ecoflow-us-2026-01.md)对照。记录命中、遗漏、额外发现与未能核实的区间。旧版脚本的结果仅供对照。

- [x] Q1–Q16 规定活动场次、两条时间轴、主促内部 L2 与 L3 的划分。
- [x] Q17–Q24 规定日期确认、推定、证据缺口和条款版本冲突的处理方式。
- [x] Q25–Q43 规定官方英文名称、最高宣传折扣、活动页价格、玩法与门槛。共 61 个人工验收案例，F01–F22 覆盖非日期字段。
- [x] Q44–Q54 定义六组输出、两条时间轴、活动分层、证据、冲突候选、截图及日期依据。
- [x] Q55–Q62 定义板块和商品顺序、最低非秒杀价、分轮秒杀价及起价标识。
- [x] Q63–Q67 定义按系列划分的发布活动、分型号阶段、日期优先级和早鸟促销关联。
- [x] Q68–Q73、Q75–Q76 明确检索窗口、调研深度、活动收录范围、异日资源及可见商品的取证口径。
- [x] Q74、Q77–Q79 明确补充布局、跨快照取价、无价商品及消失板块的保留方式。
- [x] 取证流程不依赖固定的 Python 采集脚本。V0.1–V0.3 的实现与实测保留在 Git 历史中。
- [ ] 按指南完成独立取证验收，并与 Schema 联调。

**下一项验收标准**　从实际回放追溯原网址、归档时间和原文。核对主促与券有效期、已结束条款、异日 Banner、跨版本商品布局、秒杀和非秒杀价格。检查不可恢复的页面是否留下明确缺口。

## 已确定的设计方向

- Q80、Q81、Q84 允许按需使用轻量工具。原始页面和索引缓存保存在本地，仓库保留精简样本与实测记录。
- Q82、Q83、Q85 常规模式默认检查每日首尾和变化版本，深度模式检查全部相关版本。保留已取得的证据和缺口。Agent 自选取证工具，按规则判定活动并生成最终 JSON。
- 启动时通过三个问题明确品牌与市场、时间范围、调研深度。
- 活动划分优先查官网活动条款，缺失时依次查官网 Banner、官网历史快照。保留可追溯的证据，不建 L4 营销触点。邮件可能含社群专属权益，不参与官网日历的划分或字段补充。
- 按市场当地日期在调研期前后各扩 7 天，跨界活动继续定向查证。按深度筛选快照，深度调研读取相关页面的全部不同版本。收录可核实的独立官网活动和公开注册会员活动，排除员工、达人及私域社群专属活动。
- 促销只保留品牌官方英文活动名，冲突时优先活动页主 Banner，仅有口号时保留官方口号。同期宣传折扣冲突则优先首页 Banner 并保留冲突，全期只记采纳后的最高宣传折扣。类别优惠归 L3。
- 只取官网活动页写明的价格。单机与套装分开，同一组合的非秒杀价取最低，秒杀价单列。不逐个 SKU 核价，不计算折后价或核查优惠叠加。
- Campaign Timeline 允许活动重叠，按 L1 主活动、L2 子活动、L3 营销玩法整理。官网明确延期另立场次，未明确延期则按同场最新有效条款更新并保留旧版。
- 结束日优先取条款、Banner 和可靠倒计时。仍缺结束日时用最后有效快照推定。两端都缺时展示首次到最后一次确认有效的推定区间，单独标注长间隔缺证，不因新活动上线截断旧活动。
- 每份 `result.json` 只含一个品牌和市场。顶层为 `metadata`、`campaigns`、`new_releases`、`evidence`、`decisions`、`coverage`。不附统计汇总。L1、L2 通过 `parent_id` 关联，L3 只进入 `mechanics`。
- 百分比和金额分别保存最高宣传值。阶梯满赠在同一玩法下分档保存门槛、比较符和奖励。直接采纳的字段引用证据。冲突、推定、计算或特殊取舍写入 `decisions`，保留候选值与证据。
- 从单份最完整的活动页快照提取 `sections`，保留所有商品及顺序。无标题或缺 Banner 截图填 `null`，无价商品只写名称。同一组合复用 `item_id`，在 `offers` 中引用实际价格所在板块。非秒杀仅记最低价，秒杀分轮记录，起价标记 `is_from`。不记录划线价和售罄状态。
- 单份最完整的快照决定 `sections`。主布局的所有商品及顺序保持原样。`supplemental_layouts` 按快照保存补充商品和实际取价位置，保留原板块名、原序号。补充商品有价时取最低非秒杀价对应位置，全期无价时仅在首次出现的板块保留名称。
- 销售组合跨快照复用 `item_id`。`offers` 指向采纳价格所在板块及证据，秒杀分轮记录。起价标记 `is_from`。不记录划线价和售罄状态。缺板块标题或 Banner 截图时填 `null`。
- 新品整体起止逐端优先采用活动页条款，再取最早阶段开始日或最晚已知结束日。未知端的 `date` 与 `evidence_id` 均为 `null`，`basis` 为 `unknown`。仅知开售日时不补结束日。早鸟阶段通过 `campaign_id` 指向促销，两条时间轴双向关联，价格只在促销侧保存。
- Schema 校验单条记录和字段组合。任务 05 需另查 ID 唯一性、引用目标、双向关联、时间先后及推算、板块顺序、价格去重。用同一份 JSON 生成可离线浏览的单文件 `report.html`。

## 开发清单

| 顺序 | 工作与入口 | 当前状态 | 完成条件 |
| --- | --- | --- | --- |
| 00 | [仓库骨架](README.md) | 已完成 | 20 个初始文件已逐一核对，含目录占位文件 |
| 01 | [活动识别](skills/marketing-calendar/references/campaign-rules.md) | 规则文档已完成 | Q1–Q16 均有对应判断案例，功能验证另计 |
| 02 | [证据采纳](skills/marketing-calendar/references/decision-rules.md) | 规则文档已完成 | Q17–Q43 均有对应判断案例，功能验证另计 |
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | `0.4.0-draft` 已验证 | Draft 2020-12 约束字段类型、必填项和空值，接受有效示例并拒绝错误结构 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) | 指南已保留，独立取证待验收 | 按 Q68–Q79 从索引回放至字段取证，记录缺口，保留跨快照价格来源。按 [Q43](skills/marketing-calendar/references/milled-guide.md) 排除邮件补录 |
| 05 | [JSON 校验](skills/marketing-calendar/scripts/validate.py)与[报告渲染](skills/marketing-calendar/scripts/render.py) | 两个脚本与 [HTML 模板](skills/marketing-calendar/assets/report-template.html) 均为占位文件 | 能检出日期和引用错误，离线 HTML 与 JSON 内容一致 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md) 与 [端到端测试](tests/) | 待集成 | 从需求确认跑到两份交付物，提供可复核的[示例](examples/)及测试结果 |

## 待定问题

| 关联任务 | 需要决定的事 |
| --- | --- |
| 05–06 | 报告生成端能否依赖 Python？用户已给出信息时是否跳过相应提问？ |
| 发布前 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-23 | 删除 `wayback.py` 和 `milled.py` 两个占位文件，保留取证指南与邮件边界规则 | 检查仓库引用和文档链接。未改校验、渲染脚本及 HTML，尚无可运行的校验与渲染测试 | 04 · 按指南复核 EcoFlow 样本 |
| 2026-12-23 | 取消固定采集脚本依赖，按[首次加入版本](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/3650f3257cf059638e5159b208437c6e2700a63a/skills/marketing-calendar/scripts/wayback.py)恢复占位文件。移除专用依赖和测试，保留历史对照样本 | 核对占位文件与初版一致，检查入口、命令引用和文档链接。未重跑在线调研 | 04 · 按指南复核 EcoFlow 样本 |
| 2026-12-23 | 按 Q80–Q85 实现 [wayback.py](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/10486e7e41bd4957f93c185e8f2dad0774b74819/skills/marketing-calendar/scripts/wayback.py) V0.1–V0.3，加入依赖、命令、精简样本和[实测记录](tests/ecoflow-us-2026-01.md) | 19 项离线测试通过。EcoFlow 美国站 1 月 125 条有效首页回放覆盖 26 天。10 个候选页，6 个对照全命中。目录与站点地图仍有缺口，未改 HTML | 04 · V0.4 取证并复查目录缺口 |
| 2026-12-23 | 将 Q68–Q79 写入[取证指南](skills/marketing-calendar/references/wayback-guide.md)，更新 Schema 和[示例](examples/result.json)，增加可选补充布局 | 本地 Test-Json 通过 17 个正例并拒绝 54 个反例。示例另通过 340 项检查，8 个错误变体均检出。未实测官网采集，未改 HTML | 04 · 实现并验证 wayback.py |
| 2026-12-23 | 用 Q44–Q67 更新[结果规范](skills/marketing-calendar/schemas/result.schema.json)与[示例](examples/result.json)，两条时间轴共用证据索引 | 本地 Test-Json 通过 12 个正例并拒绝 42 个反例。另对示例做了 241 项检查。仓库校验脚本仍待实现，未改 HTML | 04 · 官网历史快照取证 |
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
