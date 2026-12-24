# DTC Calendar Excavator · 开发进度

**更新于 2026-12-24**　Q318 选 B。[EcoFlow 美国站 2026 年 1 月的实测 JSON](examples/result.json) 是当前唯一报告样本。[首测](tests/ecoflow-us-2026-01-p08.md)命中 6/6 个已知页面，保留 3 项警告。新品及邮件的实际内容待补测，HTML 尚未生成。

P07 的 [Skill 入口](skills/marketing-calendar/SKILL.md)和四份执行指南已整合。`0.1.0-alpha.1` 使用 `Q1-Q316`，正式 Schema 仍为 `0.6.0-draft`。Q226–Q316 的 91 项决定已写入文档，见[变更记录](skills/marketing-calendar/references/changelog.md)。已完成[静态检查与十项模拟演练](tests/skill-walkthrough.md)，历史 Q86–Q94 缺少逐项原文。

## 下次从这里继续

**Q319 · 讨论 P05 报告首屏。** 用 EcoFlow 实测样本讨论促销、板块、玩法、价格、证据和缺口的展示。未确认新品发布，Milled 档案受限，发送量未知。可先核对空列表及覆盖说明。取得真实新品与邮件记录后再验收对应内容，邮件从阶段 07 补测并重做合并与校验。待 P05、P06 完成后验收离线 HTML 与完整压缩包。

**现行边界**　Q126 保留[证据采纳规则 Q43](skills/marketing-calendar/references/decision-rules.md)。官网活动与新品独立取证，邮件不补写官网字段。Q152 取消 Q116 的邮件摘要要求。只在 `emails` 中保存正式邮件，待确认线索进入 `coverage.milled.gaps`，不分配邮件 ID。

## 后续开发计划

保留 P01–P09 和旧任务 00–06 的编号。按用户确认的顺序先整合 P07，再做 P08 首轮 JSON 实测，接着完成 P05 模板和 P06 报告生成指南，再验收完整流程、多品牌及跨行业案例，最后做 P09 发布准备。只开发指南，不开发 Python 脚本。

| 步骤 | 工作与交付物 | 状态 | 验收标准 |
| --- | --- | --- | --- |
| P01 | 重写 [milled-guide.md](skills/marketing-calendar/references/milled-guide.md) | 指南已完成，档案访问受限 | 能按品牌、市场和时间范围查找邮件，说明筛选、去重、缺失、访问失败与上下文控制方法。 |
| P02 | 确定邮件关联与证据采纳规则，复核 Q43 | 已核对文档案例，真实邮件待验 | 用具体案例验证邮件如何关联促销和新品、冲突如何处理。同步核对 [活动识别](skills/marketing-calendar/references/campaign-rules.md)、[证据采纳](skills/marketing-calendar/references/decision-rules.md)、两份取证指南和 [Skill 入口](skills/marketing-calendar/SKILL.md)，消除相互矛盾的要求。 |
| P03 | 更新 [result.schema.json](skills/marketing-calendar/schemas/result.schema.json) 和 [examples/result.json](examples/result.json) | 邮件结构已完成，已在 `0.6.0-draft` 回归验证 | 七个顶层字段、单向邮件关联和按来源区分的覆盖缺口。官网证据与取舍记录独立保留。EcoFlow 样本通过结构核对。邮件非空时的检查见历史校验案例，真实邮件待验。 |
| P04 | [跨记录校验指南](skills/marketing-calendar/references/validation-rules.md)和[人工验收案例](tests/validation-cases.md) | 规则已完成，自动校验未实现 | 先检查 Schema，再核对 ID、证据、层级、时间、布局与价格、邮件和缺口。V01–V35 确认错误、警告、通过和跳过的范围。 |
| P07 | [SKILL.md](skills/marketing-calendar/SKILL.md) 及执行指南 | Alpha 指南已整合 | 明确 12 阶段的前置关系、产出、完成与异常处理条件。按 Q316 静态核对并演练 10 种情形，记录历史缺口及实测边界。 |
| P08 | [真实数据端到端测试](tests/) | [首轮部分交付](tests/ecoflow-us-2026-01-p08.md) | 先用 EcoFlow 验证取证及 JSON，模板可用后补齐全流程并完成第二、三轮。记录调研准确率、邮件关联准确率、上下文消耗、时间及两份交付物的质量。 |
| P05 | 确定 [report-template.html](skills/marketing-calendar/assets/report-template.html) | 实测样本已确定，版式待讨论 | 使用 EcoFlow 实测数据核对促销层级、活动详情、板块、报价、玩法、证据、缺口及冲突。新品阶段与邮件关联须用真实记录补验。 |
| P06 | 编写 HTML 报告生成指南 | 待 P05 | 用同一份已验收的 JSON 和配套资源生成离线单文件 [report.html](examples/report.html)，核对展示、链接和数据一致性。目前示例仍为占位页。 |
| P09 | 完善 [README.md](README.md) 并准备发布 | 待准备 | 补足安装用法、支持的环境、可用工具及替代办法、实测示例、文件大小和上下文开销。确认许可、使用统计与隐私边界。 |

### P08 的三轮验收

1. **EcoFlow 美国站，2026 年 1 月。** 先按 [Wayback 指南](skills/marketing-calendar/references/wayback-guide.md) 独立查找活动页，再与[六组历史样本](tests/ecoflow-us-2026-01.md)对照。记录命中、遗漏、额外发现和无法核实的区间。旧脚本结果仅作对照。另按新规则核对邮件关联，避免邮件线索影响官网独立测试。
2. **Jackery 与 BLUETTI 美国站。** 在不同品牌的页面及邮件结构下复核相同规则，检查两份交付物能否一致呈现。
3. **其他行业的 DTC 品牌。** 记录跨行业使用时的适用范围、失败案例及需要调整的规则。

## 已有工作与验收基线

- [x] Q1–Q16 规定活动场次、两条时间轴、主促内部 L2 与 L3 的划分。
- [x] Q17–Q24 规定日期确认、推定、证据缺口和条款版本冲突的处理方式。
- [x] Q25–Q43 规定官方英文名称、最高宣传折扣、活动页价格、玩法与门槛。共 61 个人工验收案例，F01–F22 覆盖非日期字段。
- [x] Q44–Q54 定义六组输出、两条时间轴、活动分层、证据、冲突候选、截图及日期依据。
- [x] Q55–Q62 定义板块和商品顺序、最低非秒杀价、分轮秒杀价及起价标识。
- [x] Q63–Q67 定义按系列划分的发布活动、分型号阶段、日期优先级和早鸟促销关联。
- [x] Q68–Q73、Q75–Q76 明确检索窗口、调研深度、活动收录范围、异日资源及可见商品的取证口径。
- [x] Q74、Q77–Q79 明确补充布局、跨快照取价、无价商品及消失板块的保留方式。
- [x] 取证流程不依赖固定的 Python 采集脚本。V0.1–V0.3 的实现与实测保留在 Git 历史中。
- [x] Q80–Q85 仍适用的轻量工具、缓存、调研深度和故障处理方法已并入[工具策略](skills/marketing-calendar/references/tool-strategy.md)。
- [x] Q95–Q126 规定邮件采集、分类、去重、双时间轴关联和取证边界，见 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)及 M01–M06。
- [x] Q127–Q174 将邮件、时间、主次分类、CTA、市场、单封完整性和三类缺口纳入新版 Schema，当时的模拟验收覆盖四封邮件和一条待确认线索。
- [x] Q175–Q225 定义跨记录校验、L3 多段日期和秒杀轮次。Q175–Q208 按逐题选择，Q209 起按用户授权采用推荐方案。校验发现错误时暂停交付，警告提示复核，缺少日期端点时只跳过无法判断的比较。
- [x] Q226–Q316 定义[任务与进度](skills/marketing-calendar/references/task-management.md)、[缓存和批次](skills/marketing-calendar/references/data-management.md)、[工具及故障处理](skills/marketing-calendar/references/tool-strategy.md)、[独立验收与交付](skills/marketing-calendar/references/delivery-guide.md)及[历史兼容性](skills/marketing-calendar/references/changelog.md)。
- [x] Q317 选 A。P08 首轮官网独立取证命中 6/6，识别 7 场主促、6 场子促销、40 项玩法。JSON 结构及跨记录复核通过，保留 3 项警告。
- [x] Q318 选 B。唯一报告样本为 [EcoFlow 美国站 2026 年 1 月](examples/result.json)。与 P08 的已验收结果逐字节一致。旧案例使用 Git 历史中的固定输入。
- [ ] 取得可核实的新品记录后验证发布阶段和双向关联。补测 Milled 采集、逐封市场判定与关联，验证真实邮件和 JSON 联调。补验离线 HTML 与完整 ZIP。

**P08 官网取证验收标准**　从实际回放追溯原网址、归档时间和原文。核对主促与券有效期、已结束条款、异日 Banner、跨版本商品布局、秒杀和非秒杀价格。检查不可恢复的页面是否留下明确缺口。

## 现行规则与设计方向

- Q80、Q81、Q84 允许按需使用轻量工具。原始页面和索引缓存保存在本地，仓库保留经确认的实测样本、历史对照页清单和测试记录。
- Q82、Q83、Q85 常规模式默认检查每日首尾和变化版本，深度模式检查全部相关版本。保留已取得的证据和缺口。Agent 自选取证工具，按规则判定活动并生成最终 JSON。
- 从请求提取品牌与市场、原始调研期、调研深度，只合并询问缺失或有歧义的项。逐品牌和市场独立执行，按依赖推进 12 个阶段。
- 活动划分优先查官网活动条款，缺失时依次查官网 Banner、官网历史快照。保留可追溯的证据，不建 L4 营销触点。邮件可能含社群专属权益，不参与官网日历的划分或字段补充。
- 邮件按同一市场时区前后各扩 7 天，跨界定向追溯。期内保留所有符合要求的营销邮件，期外只保留关联到本次收录对象的邮件。每封最多关联一个 L1 和一个新品发布，分开判断，均可留空。同一封只记一次。
- 按市场当地日期在调研期前后各扩 7 天，跨界活动继续定向查证。按深度筛选快照，深度调研读取相关页面的全部不同版本。收录可核实的独立官网活动和公开注册会员活动，排除员工、达人及私域社群专属活动。
- 促销只保留品牌官方英文活动名，冲突时优先活动页主 Banner，仅有口号时保留官方口号。同期宣传折扣冲突则优先首页 Banner 并保留冲突，全期只记采纳后的最高宣传折扣。类别优惠归 L3。
- 只取官网活动页写明的价格。单机与套装分开，同一组合的非秒杀价取最低，秒杀价单列。不逐个 SKU 核价，不计算折后价或核查优惠叠加。
- Campaign Timeline 允许活动重叠，按 L1 主活动、L2 子活动、L3 营销玩法整理。官网明确延期另立场次，未明确延期则按同场最新有效条款更新并保留旧版。
- 结束日优先取条款、Banner 和可靠倒计时。仍缺结束日时用最后有效快照推定。两端都缺时展示首次到最后一次确认有效的推定区间，单独标注长间隔缺证，不因新活动上线截断旧活动。
- 每份 `result.json` 只含一个品牌和市场。`0.6.0-draft` 必填 `metadata`、`campaigns`、`new_releases`、`emails`、`evidence`、`decisions`、`coverage`，不附统计汇总。原官网覆盖信息移至 `coverage.wayback`，邮件档案覆盖情况放在 `coverage.milled`。旧版数组结构不再接受。L1、L2 通过 `parent_id` 关联，L3 只进入 `mechanics`。
- L3 的独立日期写入 `periods`，无日期填 `[]`。所有秒杀报价必填 `round_id`，官网无法确认时填 `null`，普通价不带该键。旧版须按[迁移规则 Q225](skills/marketing-calendar/references/validation-rules.md)转换。
- 邮件先去重并筛选，按当地时间、仅有原始时间、完全缺失时间分组排序后，从 `M001` 开始编号。`campaign_id`、`new_release_id` 分别允许为空。档案遍历完整时，单封 `partial` 不降低整体状态。未执行采集时保留 `emails: []` 并标记 `not_run`。
- 百分比和金额分别保存最高宣传值。阶梯满赠在同一玩法下分档保存门槛、比较符和奖励。直接采纳的字段引用证据。冲突、推定、计算或特殊取舍写入 `decisions`，保留候选值与证据。
- 单份最完整的快照决定 `sections`，保留原顺序。缺板块标题或 Banner 截图填 `null`。`supplemental_layouts` 保留其他快照中的补充商品和实际取价位置，允许跳号。无价商品只记名称，仅在补充快照出现的无价商品取首次观察位置。
- 同一销售组合跨场次、跨快照复用 `item_id`。`offers` 引用实际板块和证据。非秒杀价按场次取最低，秒杀分轮保留。同一轮同品同条件价格冲突报 Error，无法确认同轮时先报 Warning。起价标记 `is_from`，不记录划线价和售罄状态。
- 新品整体起止逐端优先采用活动页条款，再取最早阶段开始日或最晚已知结束日。未知端的 `date` 与 `evidence_id` 均为 `null`，`basis` 为 `unknown`。仅知开售日时不补结束日。早鸟阶段通过 `campaign_id` 指向促销，两条时间轴双向关联，价格只在促销侧保存。
- 结构校验、跨记录检查和原始证据复核见[验收指南](skills/marketing-calendar/references/delivery-guide.md)。每项固定交付 JSON 和 HTML，另配所引截图及 ZIP。HTML 未就绪时，先交付合格 JSON 及所引截图，标明欠交项并保留补生成任务。

## 开发清单（原任务编号）

| 顺序 | 工作与入口 | 当前状态 | 完成条件 |
| --- | --- | --- | --- |
| 00 | [仓库骨架](README.md) | 已完成 | 20 个初始文件已逐一核对，含目录占位文件 |
| 01 | [活动识别](skills/marketing-calendar/references/campaign-rules.md) | 规则文档已完成 | Q1–Q16 均有对应判断案例，功能验证另计 |
| 02 | [证据采纳](skills/marketing-calendar/references/decision-rules.md) | 规则文档已完成 | Q17–Q43 均有对应判断案例，功能验证另计 |
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | `0.6.0-draft` 已验证 | Draft 2020-12 约束字段类型、必填项和空值，接受有效示例并拒绝错误结构 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) | 指南已保留，独立取证验收见 P08 | 按 Q68–Q79 从索引回放至字段取证，记录缺口，保留跨快照价格来源。按 [Q43](skills/marketing-calendar/references/decision-rules.md) 和 [Q126](skills/marketing-calendar/references/milled-guide.md) 排除邮件补录 |
| 05 | [校验规则](skills/marketing-calendar/references/validation-rules.md)与[报告模板](skills/marketing-calendar/assets/report-template.html) | 规则已验收，模板仍占位 | Agent 按指南核对结构、跨记录关系和证据。待 P05、P06 验收实际离线报告。仓库旧脚本占位文件未改动。 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md)与[模拟验收](tests/skill-walkthrough.md) | 官网与 JSON 首测完成，邮件及 HTML 待验 | 补测 Milled，具备模板后核实两份交付物和打包结果。 |

## 待定问题

| 关联步骤 | 需确认的内容 |
| --- | --- |
| P05 · Q319 | 报告首屏优先展示哪些内容？ |
| P05 · 展示 | 确定邮件位置，确保已关联与未关联的邮件均可查看且不重复计数。新品只有节点时如何展示区间？ |
| P07 · 历史依据 | 已查仓库中的历史进度及相关提交，Q86–Q94 仅见范围引用。取得原始决定后再核对适用性，不据此补写规则。 |
| P09 · 发布 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-24 | Q318 选 B。将 [EcoFlow 实测数据](examples/result.json) 设为唯一报告样本，更新取证和验收示例，历史案例固定到原提交 | 与已验收 JSON 一致，结构与引用复核通过，保留 Q179、Q209 共 3 项警告。未加入模拟新品或邮件，未改脚本或模板 | Q319 讨论报告首屏，真实新品及邮件待补验 |
| 2026-12-24 | P08 · Q317 选 A。[EcoFlow 美国站 2026 年 1 月首测](tests/ecoflow-us-2026-01-p08.md)独立命中 6/6，核对 381 条证据、288 条报价。仅新增测试记录并更新进度 | JSON 校验 0 错误、3 警告，部分 ZIP 试解压一致。未确认新品发布。Milled 要求注册，邮件数量和关联准确率未知。未生成 HTML | Q318 确认邮件补测与模板设计的先后 |
| 2026-12-24 | P07 · Q226–Q316。整合入口、四份执行指南和版本变更记录，更新取证与验收链接。`0.1.0-alpha.1`，正式结构不变 | 核对 91 个新编号、12 阶段、5 段相互引用的 JSON 示例、文档链接及 Q209 正反例。10 项虚构场景推演符合预期。Q86–Q94 原文缺失，未在线采集、渲染或打包，未改脚本 | P08 · EcoFlow 美国站 2026 年 1 月真实取证与 JSON 验收 |
| 2026-12-24 | P04 · Q175–Q225。新增[校验指南](skills/marketing-calendar/references/validation-rules.md)和[案例](tests/validation-cases.md)，更新 `0.6.0-draft` 结构、示例及相关指南 | 临时用 Ajv 8 验证结构，91 个正例通过，231 个反例被拒绝。复核 161 个跨记录场景和 V01–V35 的预期。旧版仅改版本号被拒，转换后通过。示例 11 条报价与来源一致，5 项日期比较因缺端点跳过。未开发项目脚本，真实采集留待 P08 | P05 · Q226 确定邮件展示位置 |
| 2026-12-24 | Q127–Q174。结果格式更新至 `0.5.0-draft`，增加邮件和分来源覆盖，取消邮件摘要。同步示例、指南及入口 | 临时使用 Ajv 8 和 ajv-formats 按 Draft 2020-12 核对，60 个结构正例通过，168 个反例被拒绝。复核示例关联、时区、排序、缺口与官网数据。未改项目脚本，未联网实测邮件 | P04 · 讨论跨记录校验 |
| 2026-12-24 | 将 Q95–Q126 写入 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)，确认 Q43 继续生效 | 核对 32 项决定、M01–M06、文档链接及两份规则、Wayback 指南和 Skill 入口。仅更新文档，未实测 Milled，未改数据结构或脚本 | P03 · Q127 讨论邮件存放位置 |
| 2026-12-23 | 确认 P01–P09 开发顺序、验收标准及三轮实测范围。计划将邮件关联到促销与新品发布 | 已核对计划、待定问题及文档链接。仅更新进度，Q43 与现行 Schema 保持不变，未运行功能测试 | P01 · 从 Q95 讨论 Milled 采集规则 |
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
