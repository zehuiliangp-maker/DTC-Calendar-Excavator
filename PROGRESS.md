# DTC Calendar Excavator · 开发进度

**更新于 2026-12-24**　唯一演示数据为 EcoFlow 美国站 2026 年 1 月的[结果 JSON](examples/result.json)，用 [render.py](skills/marketing-calendar/scripts/render.py) 和[正式模板](skills/marketing-calendar/assets/report-template.html)生成[离线报告](examples/report.html)。报告已加上项目和作者链接，商品板块不再显示秒杀时间。当前[结果规范](skills/marketing-calendar/schemas/result.schema.json)只接受 `0.6.0-draft`。渲染前仍需按指南校验，自动跨记录校验尚未实现。

## 下次从这里继续

**P07 · 完善 [SKILL.md](skills/marketing-calendar/SKILL.md)**　入口已列出渲染命令。下一步补齐触发条件、输入、取证顺序、缓存和失败处理，梳理 Q80–Q94，核对从调研、校验到交付两份文件的完整流程。P08 再用真实数据独立验收。

**复现报告**　在仓库根目录运行 `python3 skills/marketing-calendar/scripts/render.py examples/result.json`，输出为 `examples/report.html`。用 `python3 -m unittest discover -s tests -p 'test_render.py'` 复核模板、输入和生成文件。报告内嵌完整 JSON 和字体，可离线交互。

**历史样本范围**　[六组对照链接](tests/fixtures/ecoflow-us-2026-01.json)包含 6 份首页和 6 份活动页快照。示例已转换为正式结果结构，官网覆盖为 `partial`。安装补贴按 Q2 以样本中首次可确认有效的 1 月 10 日首页推定起点，明示截止日为 2 月 15 日。Power Up the New Year 按该活动页条款取 1 月 31 日，保留 Banner 的 2 月 1 日候选值。新品没有可核实的阶段日期，邮件未采集。本次未执行 P08 的独立发现测试。

### P05 定稿版式与展示字段

| 位置 | 来源 | 展示要求 |
| --- | --- | --- |
| 页头 | `metadata.brand`、`market`、`period`、本地 Logo 素材 | 品牌名左侧放 Logo，保留市场和采集起止日期。两条时间轴共用完整采集范围，移除周月筛选和翻页。 |
| Campaign Timeline | `campaigns[].name`、`start.date`、`end.date` | 甘特条标活动名，点击打开右侧活动卡片。 |
| 活动卡片 | `parent_id`、`max_discount`、`mechanics[]` | 列出子活动名称和起止日期。Benefits 每项为独立折叠框，标题显示权益名称，展开后在下方左对齐显示适用范围、门槛、时段与条件。 |
| 商品板块 | `sections[].products[]`、`supplemental_layouts[]`、场次及每日轮换的 `offers[]` | 按板块列商品名称和价格，附超链接。补充快照只提供数据，界面不展示快照入口及抓取时间。Flash Sale 隐藏日期、时长与报价截止时间，子活动保留原名和档期。保留起价、套装、轮次及限购等条件。 |
| New Release | `new_releases[].name`、`stages[]` | 时间轴写新品名称，以点标阶段。点击打开右侧新品卡片。 |
| 新品卡片 | `stages[].name`、`type`、`start.date`、`end.date`、`product_ids` | 分阶段显示适用型号与日期范围。只知开售日时只显示该日。 |
| 页脚 | `render.py` 中的 GitHub 链接 | 在 New Release 下方居中显示 Powered by DTC Calendar Excavator \| Zehui Liang。项目名链接到代码仓库，作者名链接到 GitHub 个人主页。 |
| 右侧卡片底部（Q226） | `emails[]`、`campaign_id`、`new_release_id` | 活动和新品分别按各自 ID 关联，同一封邮件只保存一次。关联邮件和全部邮件仅展示主分类、发送时间和标题，有链接时可点击标题。保留 JSON 中的 `preheader`，页面不显示邮件简介。 |

页面直接显示已采纳的数据，不在数据旁添加备注、推定说明或候选值。保留活动、子活动、新品、商品及邮件的链接，统一去掉外链箭头。证据、取舍和覆盖缺口继续保留在 JSON 中。

**当前模板行为**　主活动上图，子活动在卡片中展示。新品阶段使用区间内的开始日或已知结束日标点。卡片底部显示关联邮件，All emails 可查看包括无关联邮件在内的全部正式邮件。多个商品板块默认展开首个，可一键展开或收起全部。补充布局只在同名板块唯一时合并。无本板块报价时仅复用同场次同组合的最低非秒杀价。商品卡有 `url` 时直达官网详情页，缺失时使用报价证据，无价商品使用布局来源。

**现行边界**　Q126 保留[证据采纳规则 Q43](skills/marketing-calendar/references/decision-rules.md)。官网活动与新品独立取证，邮件不补写官网字段。Q152 取消 Q116 的邮件摘要要求。只在 `emails` 中保存正式邮件，待确认线索进入 `coverage.milled.gaps`，不分配邮件 ID。

## 后续开发计划

以下九步按执行顺序排列。P01–P09 用于本轮计划，原任务编号 00–06 保留，便于追溯工作记录。

| 步骤 | 工作与交付物 | 状态 | 验收标准 |
| --- | --- | --- | --- |
| P01 | 重写 [milled-guide.md](skills/marketing-calendar/references/milled-guide.md) | 指南已完成，待实测 | 能按品牌、市场和时间范围查找邮件，说明筛选、去重、缺失、访问失败与上下文控制方法。 |
| P02 | 确定邮件关联与证据采纳规则，复核 Q43 | 已确认，已核对文档案例 | 用具体案例验证邮件如何关联促销和新品、冲突如何处理。同步核对 [活动识别](skills/marketing-calendar/references/campaign-rules.md)、[证据采纳](skills/marketing-calendar/references/decision-rules.md)、两份取证指南和 [Skill 入口](skills/marketing-calendar/SKILL.md)，消除相互矛盾的要求。 |
| P03 | 更新 [result.schema.json](skills/marketing-calendar/schemas/result.schema.json) 和 [examples/result.json](examples/result.json) | 邮件结构已完成，已在 `0.6.0-draft` 回归验证 | 七个顶层字段、单向邮件关联和按来源区分的覆盖缺口。官网证据与取舍记录独立保留。新版示例通过，旧版和错误结构被拒绝。 |
| P04 | [跨记录校验指南](skills/marketing-calendar/references/validation-rules.md)和[人工验收案例](tests/validation-cases.md) | 规则已完成，自动校验未实现 | 先检查 Schema，再核对 ID、证据、层级、时间、布局与价格、邮件和缺口。V01–V35 确认错误、警告、通过和跳过的范围。 |
| P05 | 确定 [report-template.html](skills/marketing-calendar/assets/report-template.html) | 已确认版式并提取正式模板 | [示例报告](examples/report.html)保留双时间轴和卡片，邮件不展示简介，商品区隐藏秒杀时间，页脚提供项目和作者链接。 |
| P06 | 开发 [render.py](skills/marketing-calendar/scripts/render.py) 和 [test_render.py](tests/test_render.py) | 已完成，13 项测试通过 | 用 Python 标准库将已校验的 JSON 和 Logo 嵌入模板，生成可离线打开的单文件 [report.html](examples/report.html)。已核对 EcoFlow 样本、日期、报价、链接与空列表。 |
| P07 | 完善 [SKILL.md](skills/marketing-calendar/SKILL.md) | 待集成 | 明确触发条件、三个输入问题、规则读取顺序、Wayback 与 Milled 采集、工具选择、缓存与上下文管理、失败处理、校验、渲染和交付。将 Q80–Q94 中仍适用的方法整理进对应指南。 |
| P08 | [真实数据端到端测试](tests/) | 待测试 | 完成下列三轮实测，记录调研准确率、邮件关联准确率、上下文消耗、执行时间及 JSON 和 HTML 报告质量。 |
| P09 | 完善 [README.md](README.md) 并准备 GitHub 发布 | 待准备 | 写清安装用法、支持的 Agent 和环境、Python 依赖与缺失时的处理办法、示例、文件大小及上下文开销。确认许可、使用统计与隐私边界。 |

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
- [x] Q95–Q126 规定邮件采集、分类、去重、双时间轴关联和取证边界，见 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)及 M01–M06。
- [x] Q127–Q174 将邮件、时间、主次分类、CTA、市场、单封完整性和三类缺口纳入新版 Schema。现有样本的邮件状态为 `not_run`，其他情形见[校验案例](tests/validation-cases.md)。
- [x] Q175–Q225 定义跨记录校验、L3 多段日期和秒杀轮次。Q175–Q208 按逐题选择，Q209 起按用户授权采用推荐方案。校验发现错误时暂停交付，警告提示复核，缺少日期端点时只跳过无法判断的比较。
- [x] P05–P06 完成正式模板和渲染，示例可重现，桌面与手机已验证双时间轴和卡片交互。
- [ ] 按指南完成官网独立取证、Milled 采集与关联实测，并与 Schema 联调。

**P08 官网取证验收标准**　从实际回放追溯原网址、归档时间和原文。核对主促与券有效期、已结束条款、异日 Banner、跨版本商品布局、秒杀和非秒杀价格。检查不可恢复的页面是否留下明确缺口。

## 现行规则与设计方向

- Q80、Q81、Q84 允许按需使用轻量工具。原始页面和索引缓存保存在本地，仓库保留精简样本与实测记录。
- Q82、Q83、Q85 常规模式默认检查每日首尾和变化版本，深度模式检查全部相关版本。保留已取得的证据和缺口。Agent 自选取证工具，按规则判定活动并生成最终 JSON。
- 启动时通过三个问题明确品牌与市场、时间范围、调研深度。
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
- Schema 核对结构和字段组合，Agent 按[跨记录指南](skills/marketing-calendar/references/validation-rules.md)另查引用、日期、报价和覆盖情况。校验清单独立保存，不改写调研结果。校验通过后用同一份 JSON 生成离线单文件 `report.html`。

## 开发清单（原任务编号）

| 顺序 | 工作与入口 | 当前状态 | 完成条件 |
| --- | --- | --- | --- |
| 00 | [仓库骨架](README.md) | 已完成 | 20 个初始文件已逐一核对，含目录占位文件 |
| 01 | [活动识别](skills/marketing-calendar/references/campaign-rules.md) | 规则文档已完成 | Q1–Q16 均有对应判断案例，功能验证另计 |
| 02 | [证据采纳](skills/marketing-calendar/references/decision-rules.md) | 规则文档已完成 | Q17–Q43 均有对应判断案例，功能验证另计 |
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | `0.6.0-draft` 已验证 | Draft 2020-12 约束字段类型、必填项和空值，接受有效示例并拒绝错误结构 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) | 指南已保留，独立取证验收见 P08 | 按 Q68–Q79 从索引回放至字段取证，记录缺口，保留跨快照价格来源。按 [Q43](skills/marketing-calendar/references/decision-rules.md) 和 [Q126](skills/marketing-calendar/references/milled-guide.md) 排除邮件补录 |
| 05 | [校验规则](skills/marketing-calendar/references/validation-rules.md)与[报告模板](skills/marketing-calendar/assets/report-template.html) | 规则已验收，模板、[渲染](skills/marketing-calendar/scripts/render.py)和[渲染测试](tests/test_render.py)完成。[自动校验](skills/marketing-calendar/scripts/validate.py)与[校验测试](tests/test_validation.py)仍为占位文件 | 能检出日期和引用错误，离线 HTML 与 JSON 内容一致 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md) 与 [端到端测试](tests/) | 待集成 | 从需求确认跑到两份交付物，提供可复核的[示例](examples/)及测试结果 |

## 待定问题

| 关联步骤 | 需确认的内容 |
| --- | --- |
| P07 · 运行环境 | 缺少 Python 时如何处理报告生成？用户已提供某项输入时是否跳过相应问题？ |
| P09 · 发布 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-24 | P05–P06 · 按用户截图在 New Release 下方新增项目与作者署名链接，商品区隐藏 Flash Sale 时间，重新生成 EcoFlow 示例，原始 JSON 未改动 | 13 项测试通过。桌面和手机核对页脚、4 条子活动档期与 262 行商品名称、价格及链接，确认截图中的两行时间已隐藏。另验证多轮报价与非时间条件保留 | P07 完善 Skill 流程和失败处理 |
| 2026-12-24 | 按用户要求将 EcoFlow 美国站 2026 年 1 月设为唯一演示，统一使用 [result.json](examples/result.json) 与 [report.html](examples/report.html)，移除虚构数据、旧图标及重复试排。商品可选 `url` 保留样本已有直链，校验案例脱离原虚构数据 | Schema 和 12 项渲染测试通过。核对 6 个主活动、4 个子活动、42 个商品板块、262 个价格位置。桌面和手机的名称、价格、起价标记、250 条商品链接与 12 个快照链接均与原样本一致。未逐一访问外链，官网仅覆盖选定快照，邮件未采集 | P07 完善 Skill 流程，P08 单独验收全月发现与邮件 |
| 2026-12-24 | P05–P06 · 品牌名左侧增加 Logo，原虚构品牌使用示例图标，EcoFlow 使用美国站官方图标。支持本地 `--logo`，无匹配图标时显示品牌名首字，未修改 JSON 规范 | 11 项渲染测试通过。浏览器覆盖 320–1440 像素间 8 种宽度，验证两份报告的页头布局、离线图片、缺图回退及活动和新品卡片。其他品牌需提供对应素材 | P07 完善 Skill 流程和失败处理 |
| 2026-12-24 | P05–P06 · 按用户截图移除邮件标题下方的简介及其样式，重新生成示例报告，清理 EcoFlow 试排中的同一段代码 | 8 项渲染测试通过。桌面与手机核对活动、新品的关联邮件及全部邮件，标题、分类、时间和已有链接保留，简介不显示。原始 JSON 未改动 | P07 完善 Skill 流程和失败处理 |
| 2026-12-24 | P05–P06 · 按用户确认的版式提取单一数据占位模板，用 Python 标准库生成 当时的虚构示例报告，补充使用说明和回归测试 | 示例通过 Draft 2020-12 Schema 校验，8 项渲染测试通过。临时浏览器测试核对桌面及手机交互、11 条不同报价、10 个阶段节点、4 封邮件和外链地址。四个桌面视图与确认版截图一致。未访问虚构外链，真实数据验收留至 P08 | P07 补全 Skill 流程和失败处理 |
| 2026-12-24 | P05 · 两份 HTML 同步移除外链箭头、补充快照入口和周月筛选，改用完整采集范围及逐项折叠的 Benefits | 临时浏览器检查覆盖 320、390、768、1024、1440 像素及单日、跨月和跨年区间。核对 54 项权益、EcoFlow 262 个报价位置、虚构示例 11 条不同报价、商品与邮件链接及新品节点。两份内嵌数据均未改动 | 核对新版卡片与商品分组，版式确认后提取模板 |
| 2026-12-24 | P05 · 用 6 组指定的 EcoFlow 历史快照输出美国站 1 月试排，保留原有虚构示例 | 12 份回放可读。临时脚本核对 6 个主活动、4 条子活动、42 个板块、262 个报价位置，250 个商品直链和 12 个活动快照回退链接。320、390、768、1024、1440 像素下卡片、折叠、报价和周月切换通过。未逐个访问当前商品页，未核验全月覆盖，不计 P08 | 对照两个版本确认长列表、商品链接和空时间轴的处理 |
| 2026-12-24 | P05 · Q226 确定邮件放在右侧窗口下方。原型试排分层活动卡片、纵向新品阶段和关联邮件，可切换全部邮件 | 临时浏览器测试通过 320、390、768、1024、1440 像素宽度。核对 3 个主活动、2 个新品、10 个阶段、11 条报价、4 封邮件的关联和链接，以及缺失值、空列表、跳转、折叠、周月切换。邮件价格未混入官网字段。示例外链为虚构地址，未测试真实页面 | 确认卡片层级、邮件字段和全部邮件入口，继续核对商品链接 |
| 2026-12-24 | P05 · 记录首批字段选择，以 Taste Skill 2.6 制作离线甘特图原型，内嵌示例 JSON 和 Instrument Sans 字体及许可 | 临时浏览器检查覆盖 320、390、768、1024、1440 像素及周、月切换，10 个阶段均能定位。桌面和手机核对 3 个主活动、2 个新品、2 个子活动、11 条报价及证据地址。虚构外链未实测，未开发正式模板和 Python 脚本 | 确认卡片版式、商品链接和邮件范围 |
| 2026-12-24 | P04 · Q175–Q225。新增[校验指南](skills/marketing-calendar/references/validation-rules.md)和[案例](tests/validation-cases.md)，更新 `0.6.0-draft` 结构、示例及相关指南 | 临时用 Ajv 8 验证结构，91 个正例通过，231 个反例被拒绝。复核 161 个跨记录场景和 V01–V35 的预期。旧版仅改版本号被拒，转换后通过。示例 11 条报价与来源一致，5 项日期比较因缺端点跳过。未开发项目脚本，真实采集留待 P08 | P05 · Q226 确定邮件展示位置 |
| 2026-12-24 | Q127–Q174。结果格式更新至 `0.5.0-draft`，增加邮件和分来源覆盖，取消邮件摘要。同步示例、指南及入口 | 临时使用 Ajv 8 和 ajv-formats 按 Draft 2020-12 核对，60 个结构正例通过，168 个反例被拒绝。复核示例关联、时区、排序、缺口与官网数据。未改项目脚本，未联网实测邮件 | P04 · 讨论跨记录校验 |
| 2026-12-24 | 将 Q95–Q126 写入 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)，确认 Q43 继续生效 | 核对 32 项决定、M01–M06、文档链接及两份规则、Wayback 指南和 Skill 入口。仅更新文档，未实测 Milled，未改数据结构或脚本 | P03 · Q127 讨论邮件存放位置 |
| 2026-12-23 | 确认 P01–P09 开发顺序、验收标准及三轮实测范围。计划将邮件关联到促销与新品发布 | 已核对计划、待定问题及文档链接。仅更新进度，Q43 与现行 Schema 保持不变，未运行功能测试 | P01 · 从 Q95 讨论 Milled 采集规则 |
| 2026-12-23 | 删除 `wayback.py` 和 `milled.py` 两个占位文件，保留取证指南与邮件边界规则 | 检查仓库引用和文档链接。未改校验、渲染脚本及 HTML，尚无可运行的校验与渲染测试 | 04 · 按指南复核 EcoFlow 样本 |
| 2026-12-23 | 取消固定采集脚本依赖，按[首次加入版本](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/3650f3257cf059638e5159b208437c6e2700a63a/skills/marketing-calendar/scripts/wayback.py)恢复占位文件。移除专用依赖和测试，保留历史对照样本 | 核对占位文件与初版一致，检查入口、命令引用和文档链接。未重跑在线调研 | 04 · 按指南复核 EcoFlow 样本 |
| 2026-12-23 | 按 Q80–Q85 实现 [wayback.py](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/10486e7e41bd4957f93c185e8f2dad0774b74819/skills/marketing-calendar/scripts/wayback.py) V0.1–V0.3，加入依赖、命令、精简样本和[实测记录](tests/ecoflow-us-2026-01.md) | 19 项离线测试通过。EcoFlow 美国站 1 月 125 条有效首页回放覆盖 26 天。10 个候选页，6 个对照全命中。目录与站点地图仍有缺口，未改 HTML | 04 · V0.4 取证并复查目录缺口 |
| 2026-12-23 | 将 Q68–Q79 写入[取证指南](skills/marketing-calendar/references/wayback-guide.md)，更新 Schema 和当时的示例，增加可选补充布局 | 本地 Test-Json 通过 17 个正例并拒绝 54 个反例。示例另通过 340 项检查，8 个错误变体均检出。未实测官网采集，未改 HTML | 04 · 实现并验证 wayback.py |
| 2026-12-23 | 用 Q44–Q67 更新[结果规范](skills/marketing-calendar/schemas/result.schema.json)与当时的示例，两条时间轴共用证据索引 | 本地 Test-Json 通过 12 个正例并拒绝 42 个反例。另对示例做了 241 项检查。仓库校验脚本仍待实现，未改 HTML | 04 · 官网历史快照取证 |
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
