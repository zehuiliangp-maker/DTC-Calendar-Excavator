# DTC Calendar Excavator · 开发进度

**更新于 2026-12-25**　当前版本 `0.1.0-alpha.8`，沿用 [12 阶段执行流程](skills/marketing-calendar/SKILL.md)，按 Q328 在新调研时确认是否采集邮件，登录后核对品牌市场和账号可查范围。正式 [Schema](skills/marketing-calendar/schemas/result.schema.json) 采用 `0.7.0-draft`，按 [Q324–Q327](skills/marketing-calendar/references/benefit-guide.md) 整理权益，仍支持校验与渲染 `0.6.0-draft`。仓库现提供 Jackery、EcoFlow、BLUETTI 美国站 2026 年 7–11 月的[三组实测样本](README.md#报告样本)。

## 下次从这里继续

**P08 第二轮已部分验收，邮件采集暂停在阶段 07。** 三个美国站已复核 9 张真实新品卡。Jackery 和 EcoFlow 共 31 封邮件关联到 7 场主促，BLUETTI 仅取得索引。尚未确认邮件与新品的直接关联。保留断点，不自动重试登录或采集。详见[第二轮实测记录](#p08-第二轮实测记录)。

**下一步**　可离线复核官网存档缺口和价格警告。仅在用户明确要求恢复后，才在同一 Agent 浏览器复核 Milled 登录、市场及可查日期，按下方清单续采。第三轮跨行业实测仍待开展。

**复现报告**　在仓库根目录按 [README](README.md#校验与复现报告) 配置依赖。对 `examples/*/result.json` 逐份运行深度校验，按[验收指南](skills/marketing-calendar/references/delivery-guide.md)复核来源及警告，再生成同目录的 `report.html`。使用 `python3 -m unittest discover -s tests -p 'test_*.py'` 复核。仅渲染时只用标准库。

### P05 定稿版式与展示字段

| 位置 | 来源 | 展示要求 |
| --- | --- | --- |
| 页头 | `metadata.brand`、`market`、`period`、本地 Logo 素材 | 品牌名左侧放 Logo，保留市场和采集起止日期。两条时间轴共用调研期及滚动位置。跨月时在 Campaign Timeline 右上角选择月份。调研期外的日期整列置灰。 |
| Campaign Timeline | `campaigns[].name`、`start.date`、`end.date` | 活动条只绘制调研期内的部分，保留原始档期与活动名。拖动可横向滚动，点击打开右侧活动卡片。 |
| 活动卡片 | `parent_id`、`max_discount`、`mechanics[]`、`coupon_terms` | 列出子活动名称链接和起止日期，隐藏子活动条件段。Benefits 按组展示独立标题，展开查看奖励、资格、动作、范围、门槛、时段和限制。通用券条款单列。 |
| 商品板块 | `sections[].products[]`、`supplemental_layouts[]`、场次及每日轮换的 `offers[]`、`bulk_prices[]` | 按板块列商品名称和价格，附超链接。额外批量起价单列。补充快照只提供数据，界面不展示快照入口及抓取时间。Flash Sale 隐藏日期、时长与报价截止时间，子活动保留原名和档期。保留起价、套装、轮次及限购等条件。 |
| New Release | `new_releases[].name`、`stages[]` | 时间轴写新品名称，以点标阶段。点击打开右侧新品卡片。 |
| 新品卡片 | `stages[].name`、`type`、`start.date`、`end.date`、`product_ids` | 各阶段默认收起，标题保留阶段名与日期，展开查看适用型号。点击时间轴节点后高亮对应阶段。只知开售日时只显示该日。 |
| 页脚 | `render.py` 中的 GitHub 链接 | 在 New Release 下方居中显示 Powered by DTC Calendar Excavator \| Zehui Liang。项目名链接到代码仓库，作者名链接到 GitHub 个人主页。 |
| Emails（Q328） | `emails[]` 的关联 ID、原始标题、发送时间和详情链接，`coverage.milled.status` | 活动和新品卡片展开后列出已关联邮件的时间与标题。无关联且档案查全时只显示 No Record on Milled。其他无关联情况只显示 View Emails on Milled，按品牌、国家码和完整档期查询。 |

预览及交付的 HTML 保留邮件标题原文，其他文案使用英文。按 [Q322](skills/marketing-calendar/references/data-management.md#q322) 在生成 JSON 时写好展示文字，阶段 10 校验并复核，阶段 11 仅填充正式模板的占位符，禁止二次加工或自行增加页面元素。每项折扣只显示一次，主活动及子活动的 `conditions[]` 只保存在 JSON 中。页面直接显示已采纳的数据，不在数据旁添加备注、推定说明或候选值。保留活动、子活动、新品、商品及 Milled 查询链接，统一去掉外链箭头。证据、取舍和覆盖缺口继续保留在 JSON 中。

**当前模板行为**　主活动上图，子活动在卡片中展示。新品阶段使用区间内的开始日或已知结束日标点。Benefits、Products、Emails 是同级折叠板块，每次打开卡片时均默认收起。新品阶段和 Emails 也默认收起。只在用户点击链接后访问外部站点，不在卡片上加数量或权限说明。多个商品板块可一键展开或收起全部。补充布局只在同名板块唯一时合并。无本板块报价时仅复用同场次同组合的最低非秒杀价。商品卡有 `url` 时直达官网详情页，缺失时使用报价证据，无价商品使用布局来源。

**现行边界**　Q126 保留[证据采纳规则 Q43](skills/marketing-calendar/references/decision-rules.md)。官网活动与新品独立取证，邮件不补写官网字段。Q152 取消 Q116 的邮件摘要要求。只在 `emails` 中保存正式邮件，待确认线索进入 `coverage.milled.gaps`，不分配邮件 ID。

## 后续开发计划

P01–P09 为当前计划，原任务编号 00–06 保留以便追溯。

| 步骤 | 工作与交付物 | 状态 | 验收标准 |
| --- | --- | --- | --- |
| P01 | 重写 [milled-guide.md](skills/marketing-calendar/references/milled-guide.md) | 已实测登录前后差异、同品牌不同市场和日期回退，1 月档案受限 | 能按品牌、市场和时间范围查找邮件，说明筛选、去重、缺失、访问失败与上下文控制方法。 |
| P02 | 确定邮件关联与证据采纳规则，复核 Q43 | 已核实邮件与主促的关联，新品关联待验 | 用具体案例验证邮件如何关联促销和新品、冲突如何处理。同步核对 [活动识别](skills/marketing-calendar/references/campaign-rules.md)、[证据采纳](skills/marketing-calendar/references/decision-rules.md)、两份取证指南和 [Skill 入口](skills/marketing-calendar/SKILL.md)，消除相互矛盾的要求。 |
| P03 | 更新 [result.schema.json](skills/marketing-calendar/schemas/result.schema.json) 和[实测样本](examples/) | 权益结构已更新，新旧两版均已回归验证 | 七个顶层字段、单向邮件关联和按来源区分的覆盖缺口。官网证据与取舍记录独立保留。三品牌样本通过结构核对。第二轮已用真实邮件核对主促引用、未关联记录和单封缺图。 |
| P04 | [跨记录校验](skills/marketing-calendar/references/validation-rules.md)及[校验脚本](skills/marketing-calendar/scripts/validate.py) | 确定性规则已自动化 | 完整 Schema、ID、证据引用、时间、层级、商品、邮件和覆盖检查，自动拦截同场完全重复的权益，人工复核原文、截断及同义表达。V01–V35 按预期通过、警告或拦截 |
| P05 | [正式模板](skills/marketing-calendar/assets/report-template.html) | 已接入 Q328 三种邮件展示状态，保留分组权益、通用券条款和商品批量起价 | 英文双时间轴和右侧卡片，邮件标题保留原文，仅允许既有模板元素。保留品牌标识、页脚和商品链接，缺口与取舍留在 JSON 中 |
| P06 | [render.py](skills/marketing-calendar/scripts/render.py) 与[测试](tests/test_render.py) | 已完成 | 原样嵌入验收后的数据，按调研期计算每个自然月的天数，不检查语言或改写文案，重复渲染结果一致 |
| P07 | [SKILL.md](skills/marketing-calendar/SKILL.md) 与执行指南 | 已整合 | 新调研、断点恢复和已有 JSON 三种入口，按 Q328 核对选择、登录、市场及日期，阶段 04–05 取证并拆合权益，阶段 09 完成英文展示字段，阶段 10 校验并复核后再渲染 |
| P08 | 真实数据端到端测试 | [首轮](tests/ecoflow-us-2026-01-p08.md)已验收，[第二轮](#p08-第二轮实测记录)部分验收，邮件暂停 | 补验新品邮件、去重与完整交付，再做跨行业实测。记录准确率、覆盖、上下文消耗、执行时间及交付物质量 |
| P09 | 完善 [README.md](README.md) 并准备发布 | 待准备 | 补足安装用法、支持的环境、可用工具及替代办法、实测示例、文件大小和上下文开销。确认许可、使用统计与隐私边界。 |

### P08 的三轮验收

1. **[EcoFlow 美国站，2026 年 1 月](tests/ecoflow-us-2026-01-p08.md)。** 先按 [Wayback 指南](skills/marketing-calendar/references/wayback-guide.md)独立查找，再与[历史样本](tests/ecoflow-us-2026-01.md)对照。已知页面命中 6/6，官网仍为部分覆盖。首轮样本经权益重整后有 7 场主促、6 场子促销、36 项权益、3 组通用用券规则和 288 条报价，另列 4 个型号的批量起价。保留两项轮次警告及一项商品代际人工复核。未确认新品阶段，1 月邮件档案受限。
2. **Jackery、EcoFlow、BLUETTI 美国站，2026 年 7–11 月。** 跨品牌复核活动划分、权益归属、真实新品、邮件关联及 JSON 与离线报告的一致性。
3. **其他行业的 DTC 品牌。** 记录跨行业使用时的适用范围、失败案例及需要调整的规则。

### P08 第二轮实测记录

**范围与结果**　2026 年 7 月 1 日至 11 月 30 日，按洛杉矶时间和美元进行深度调研。三家官网和 Milled 均为部分覆盖（`partial`）。官网引用 147 个快照版本、2,363 条证据。新品按发布活动统计，报价含 8 条逐日轮换价。

| 美国站 | 主促 | 子促 | 权益 | 报价 | 新品 | 已收录邮件 | 已关联主促的邮件 | 完整长图 | 待核索引 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Jackery | 19 | 8 | 167 | 550 | 1 | 33 | 30 | 33 | 182 |
| EcoFlow | 27 | 49 | 65 | 913 | 3 | 1 | 1 | 待补 1 张 | 237 |
| BLUETTI | 17 | 3 | 64 | 320 | 5 | 仅有索引 | 待核 | 待采 | 153 |
| **合计（已核实部分）** | **63** | **60** | **296** | **1,783** | **9** | **34** | **31** | **33** | **572** |

**仓库样本**　[Jackery](examples/jackery-us-2026-07_11/) · [EcoFlow](examples/ecoflow-us-2026-07_11/) · [BLUETTI](examples/bluetti-us-2026-07_11/)。每个目录包含配套的 `result.json` 和 `report.html`。上表的长图数量按原始交付统计。公开样本省略了 Jackery 的 33 张邮件长图，将对应邮件标为 `partial`，并在每封邮件的缺口记录中注明原因。原始交付和采集断点保持不变。

**已验证**

- **官网与新品**　Jackery 的 HomePower 1000 Plus V2 早鸟期为 8 月 27 日至 9 月 3 日。EcoFlow 的 TITAN 5000 系列在 11 月 3 日由早鸟转入开售。BLUETTI 的 12 月 6 日存档条款明确写出 Pioneer 5000 预登记从 11 月 30 日开始。上述阶段均有官网依据，邮件未用于补写档期。
- **邮件归属**　31 封邮件对应 7 场主促，另 3 封 Jackery 邮件保留为未关联。11 月 9 日的 HomePower 产品对比邮件已过早鸟期，缺少新的发布依据。10 月 20 日和 22 日两封同题邮件经核实为不同发送，分别保留。
- **报告与交付**　69 项回归测试通过。三份 JSON 深度校验均为 0 错误，离线 HTML 内嵌数据与 JSON 一致，ZIP 试解压通过。用 210 张分屏复核了 33 张长图的首尾和拼接。首次阶段打包约用 22 分钟，含并行处理和等待登录，未取得完整上下文用量。
- **卡片**　在 1440 和 390 像素宽度下分别检查同一批 72 张卡片。双时间轴切月同步，重新打开时各板块默认收起。7 张主促卡列出邮件原题和当地发送时间。其余 56 张主促卡和 9 张新品卡均显示 `View Emails on Milled`，已离线核对品牌、国家码及完整档期参数。

**遇到的问题**

- **档案与权限**　7 个标为 US 的档案共取得 608 条索引。账号当时可手动选择 6 月 25 日至 12 月 24 日，覆盖调研期。前后各扩 7 天的检索窗口为 6 月 24 日至 12 月 7 日，首日仅在默认列表看到部分记录。排除 1 封指向加拿大站的 EcoFlow 加元邮件及 1 封期外无关联的 Jackery 邮件后，已收录 34 封，剩余 572 条待核。跨档案可能重复，无法据此估算完整发送量或关联准确率。
- **采集中断**　Milled 限流后要求重新登录，恢复时云浏览器未取得有效会话，用户反馈 Cloudflare 验证失败。按用户要求暂停在线采集。7–9 月邮件正文尚未核实，10–11 月仅部分核实。EcoFlow 11 月 30 日的 Cyber Monday 邮件已关联黑五主促，但只取得首屏，长图留空。
- **条款与跨月边界**　复核后将 Jackery 两场会员活动的双倍积分改回普通积分，补上返场期间适用的三倍积分。EcoFlow 补录了满 900 美元赠品的排除型号，以及计划于 6 月 30 日开播、按默认 24 小时规则延续到 7 月 1 日的直播优惠。32 场直播按排期统计，实际开播情况未知。
- **官网与价格**　部分日期无快照，会员解锁价和闪购轮次有缺口。EcoFlow C08M 三组会员价无法确认轮次，保留 3 项 Q209 警告。因缺日期端点，Q210 跳过 23 项比较（EcoFlow 5 项、BLUETTI 18 项）。缺少完整对照清单，官网活动召回率未知。

**待验证（在线项保持暂停）**

- [ ] 回查 EcoFlow 会员价轮次、RIVER Gen4 早鸟与预订起止日、Jackery 黑五后段订阅转盘是否继续开放，以及 BLUETTI 闪购边界。无新证据时保留缺口。
- [ ] 获准恢复后，先补 EcoFlow 已收录邮件的长图，再分批核对 572 条索引的市场、发送时区、正文和主要落地页。按实际发送去重，补齐新增收录的长图。573 项待办中，补图单独计 1 项。
- [ ] 优先核对 55 条新品线索，按品牌、列表日期和标题分为 29 组（Jackery 2、EcoFlow 20、BLUETTI 7）。逐封独立判断主促与新品归属，验证同封双关联只计一次。候选不计入已关联邮件。
- [ ] 用真实档案验证登录后查询参数是否生效。只有查全且无关联的卡片才应显示 `No Record on Milled`，本轮仅有离线用例通过。补采后重跑合并、深度校验、双端卡片和解压检查。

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
- [x] Q318 当时选 B，以 [EcoFlow 美国站 1 月数据](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/85b44ebc7819fc5d246855a2f4bb655d9a3bb3cd/examples/result.json)为唯一报告样本。现已按用户要求替换为 [P08 第二轮三品牌样本](README.md#报告样本)，首轮案例通过 Git 历史复查。
- [x] Q319 完成双时间轴与详情卡片定稿、品牌图标、署名和商品跳转。核对 18 个布局快照，在 `6ce979b` 中仅补入 368 个可核实的商品直链，当时移除这些字段可逐字节还原首测 JSON。
- [x] Q320 采用 main 的 12 阶段与当前渲染脚本，整合确定性校验和 Agent 证据复核。已提供的输入直接采用，缺项合并询问。缺 Python 先寻找可用环境，HTML 仍受阻时按 Q290 部分交付。两源均无有效结果时保留进度并暂缓正式报告。
- [x] Q321 预览与正式报告只用英文，不新增模板外元素。核对英文样本、主活动折扣、子活动限制、折叠权益及商品报价，完成模板一致性回归测试。
- [x] Q322 英文要求前移至 JSON 生成和验收，渲染只用已验收的数据。隐藏子活动条件段并保留 JSON 中的条款。已复核权益、报价、子活动名称、链接和日期。
- [x] Q323（已由 Q328 取代）当时默认跳过邮件采集和关联，保留 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)。卡片底部按品牌关键词、市场和日期生成外链，邮件原文保留在 JSON 内。已核对活动、模拟新品和旧数据的离线行为。
- [x] Q324–Q327 将[权益整理](skills/marketing-calendar/references/benefit-guide.md)接入 04、05、09、10、11。已用 EcoFlow 样本核对独立标题、多证据、期限、分组及移出内容，P08 第二轮已跨品牌复核积分倍率、赠品门槛与排除条件。
- [x] Q328 在常规和深度调研中确认是否采集邮件。已验证同一浏览器的登录差异、EcoFlow 美加档案识别和日期权限回退。V3 活动卡片的三个板块同级且默认收起，三种 Emails 展示结果及旧版报告已离线验证。
- [x] P08 第二轮用真实新品复核阶段展示与整场查询日期，验证已关联主促和档案未查全时的邮件展示。
- [ ] P08 第二轮邮件采集保持暂停。新品关联、跨档案去重、真实空状态和长图补齐见[待验证项](#p08-第二轮实测记录)。

**P08 官网取证验收标准**　从实际回放追溯原网址、归档时间和原文。核对主促与券有效期、已结束条款、异日 Banner、跨版本商品布局、秒杀和非秒杀价格。检查不可恢复的页面是否留下明确缺口。

## 现行规则与设计方向

- Q80、Q81、Q84 允许按需使用轻量工具。原始页面和索引缓存保存在本地，仓库保留经确认的实测样本、历史对照页清单和测试记录。
- Q82、Q83、Q85 常规模式默认检查每日首尾和变化版本，深度模式检查全部相关版本。保留已取得的证据和缺口。Agent 自选取证工具，按规则判定活动并生成最终 JSON。
- 从请求提取品牌与市场、原始调研期、调研深度及邮件选择，只合并询问缺失或有歧义的项。逐品牌和市场独立执行，按依赖推进 12 个阶段。
- 活动划分优先查官网活动条款，缺失时依次查官网 Banner、官网历史快照。保留可追溯的证据，不建 L4 营销触点。邮件可能含社群专属权益，不参与官网日历的划分或字段补充。
- 常规和深度调研在用户同意采集后检查 Agent 浏览器中的 Milled 会话，未登录时请用户接管登录。选择不采集或跳过登录时 07、08 记为 `skipped`，官网继续。登录后先反馈档案市场、账号可查范围与实际筛选结果，仅采集可查部分，按实际缺口记录覆盖。报告查询使用记录自身的完整档期，缺失端点时参考已知阶段，按[交付指南](skills/marketing-calendar/references/delivery-guide.md)处理。同期结果不能证明邮件与活动关联。
- 按市场当地日期在调研期前后各扩 7 天，跨界活动继续定向查证。按深度筛选快照，深度调研读取相关页面的全部不同版本。收录可核实的独立官网活动和公开注册会员活动，排除员工、达人及私域社群专属活动。
- 促销只保留品牌官方英文活动名，冲突时优先活动页主 Banner，仅有口号时保留官方口号。同期宣传折扣冲突则优先首页 Banner 并保留冲突，全期只记采纳后的最高宣传折扣。类别优惠归 L3。官网明确将件数和优惠配对时保留相应门槛与力度，不补写宣传上限。
- 只取官网活动页写明的价格。单机与套装分开，同一组合的非秒杀价取最低，秒杀价单列。不逐个 SKU 核价，不计算折后价或核查优惠叠加。
- Campaign Timeline 允许活动重叠，按 L1 主活动、L2 子活动、L3 营销玩法整理。官网明确延期另立场次，未明确延期则按同场最新有效条款更新并保留旧版。
- 结束日优先取条款、Banner 和可靠倒计时。仍缺结束日时用最后有效快照推定。两端都缺时展示首次到最后一次确认有效的推定区间，单独标注长间隔缺证，不因新活动上线截断旧活动。
- 每份 `result.json` 只含一个品牌和市场。`0.7.0-draft` 必填 `metadata`、`campaigns`、`new_releases`、`emails`、`evidence`、`decisions`、`coverage`，不附统计汇总。原官网覆盖信息移至 `coverage.wayback`，邮件档案覆盖情况放在 `coverage.milled`。旧版数组结构不再接受。L1、L2 通过 `parent_id` 关联，L3 只进入 `mechanics`。同场按获益规则合并，跨场不互补事实。每项必填 `type`、`title`、`group`、`periods`、`evidence_ids`。通用用券规则与额外批量起价分别归活动的 `coupon_terms` 和 `bulk_prices`。
- L3 的独立日期写入 `periods`，无日期填 `[]`。所有秒杀报价必填 `round_id`，官网无法确认时填 `null`，普通价不带该键。旧版须按[迁移规则 Q225](skills/marketing-calendar/references/validation-rules.md)转换。
- 仅启用邮件采集时，先去重并筛选，按当地时间、仅有原始时间、完全缺失时间分组排序后，从 `M001` 开始编号。`campaign_id`、`new_release_id` 分别允许为空。档案遍历完整时，单封 `partial` 不降低整体状态。未执行采集时保留 `emails: []` 并标记 `not_run`。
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
| 03 | [JSON Schema](skills/marketing-calendar/schemas/result.schema.json) | `0.7.0-draft` 与历史 `0.6.0-draft` 均已验证 | Draft 2020-12 约束字段类型、必填项和空值，接受有效示例并拒绝错误结构 |
| 04 | [官网快照](skills/marketing-calendar/references/wayback-guide.md) | 指南已保留，独立取证验收见 P08 | 按 Q68–Q79 从索引回放至字段取证，记录缺口，保留跨快照价格来源。按 [Q43](skills/marketing-calendar/references/decision-rules.md) 和 [Q126](skills/marketing-calendar/references/milled-guide.md) 排除邮件补录 |
| 05 | [校验](skills/marketing-calendar/scripts/validate.py)和[报告](skills/marketing-calendar/scripts/render.py) | 脚本及回归测试完成 | 结构与确定性规则自动检查，来源语义人工复核。核对离线报告与已验收 JSON 一致 |
| 06 | [Skill 入口](skills/marketing-calendar/SKILL.md)与[验收](tests/skill-walkthrough.md) | 12 阶段已整合，P08 第二轮部分验收 | 补验邮件与新品关联，完成跨行业调研 |

## 待定问题

| 关联步骤 | 需确认的内容 |
| --- | --- |
| P07 · 历史依据 | 已查仓库中的历史进度及相关提交，Q86–Q94 仅见范围引用。取得原始决定后再核对适用性，不据此补写规则。 |
| P09 · 发布 | 选择许可协议，确认是否需要使用统计及其隐私边界。 |

## 工作记录

最新记录放在最前。只记录对接手有帮助的变化，详细修改保留在 Git 历史中。

| 日期 | 完成内容与依据 | 验证结果或未完成项 | 下一步 |
| --- | --- | --- | --- |
| 2026-12-25 | 将 [P08 第二轮三品牌样本](README.md#报告样本)按品牌分目录保存，移除 EcoFlow 1 月 JSON 和 HTML，首测记录链接固定到历史版本 | 69 项测试通过。三份样本深度校验 0 错误，保留 3 项警告、23 项日期比较跳过。HTML 可逐字节复现，72 张卡片均通过桌面和手机宽度的离线检查 | 保持阶段 07 暂停，等用户明确要求后再续采 |
| 2026-12-25 | [P08 第二轮](#p08-第二轮实测记录) · 三品牌美国站 7–11 月深度实测，确认 63 场主促、9 项新品 | 72 张卡片双端复核。34 封邮件中 31 封关联主促，33 张完整长图。限流后登录受阻，按用户要求暂停阶段 07 | 保留断点。仅在用户明确要求恢复后补图、核对 572 条索引及其中 29 组新品候选 |
| 2026-12-25 | Q328 · 按确认的 V3 更新三个同级折叠板块、邮件采集选择、登录交接、品牌市场和日期范围反馈，重渲染示例和旧版原型 | 69 项测试通过。实测样本 0 错误、2 项原有警告、6 项缺端点跳过。四种宽度核对 7 张卡片，新旧报告内嵌数据均未变化。[登录实测](tests/ecoflow-us-2026-01-p08.md)可读取近期美国档案，1 月受限。关联及空状态使用临时数据验证 | P08 在可查档期核对真实关联及新品，继续跨品牌复测 |
| 2026-12-24 | Q324–Q327 · 将 [Benefit Guide](skills/marketing-calendar/references/benefit-guide.md) 接入既有 Skill，更新 Schema、校验、卡片与 [EcoFlow 样本](tests/ecoflow-us-2026-01-p08.md)。保留 381 条证据和 288 条报价，40 条原玩法整理为 36 项权益、3 组通用券条款和 1 组批量起价 | 66 项测试通过。新版 0 错误、2 项原有 Q209 警告，6 项 Q210 比较缺日期端点。离线核对 4 种宽度、7 张卡片及 317 行报价。旧版可校验和渲染。未新增外部取证 | P08 用真实新品及更多品牌复核档期、同场拆合与跨场差异 |
| 2026-12-24 | Q323 · 默认跳过 07、08，保留邮件指南和 JSON 兼容性。将活动、新品的邮件列表改为 View Emails on Milled，同步更新[正式报告](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/87be366bb34a18fb72b93279268b8d1b1d30025e/examples/report.html)与[跨月示意](prototypes/campaign-timeline/index.html)，内嵌数据未变 | 54 项测试通过。样本 0 错误，保留 2 项 Q209 警告。Chromium 离线检查 5 种宽度、100 次打开详情、35 次新标签请求和 21 组地区输入。新品使用临时数据。未验证登录后筛选 | P08 补验真实新品及更多品牌，另核对 Milled 登录后是否保留查询参数 |
| 2026-12-24 | P05–P06 · 接入月份菜单、双时间轴拖动与期外灰色列，去掉两处提示。权益、商品板块和新品阶段默认收起。重渲染[实测报告](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/58e3c88db6982c8d059dfb473574e809a462e0dc/examples/report.html)，其 JSON 未改。[跨月界面示意](prototypes/campaign-timeline/index.html)采用历史提交 `e3eb1f5` 的六场主促，调研期仅为演示改至 2 月 5 日 | 51 项测试通过。Chromium 验证 18 种宽度、跨年、闰年 2 月、键盘、触控和拖动。检查活动卡片和临时新品数据的展开、重新打开与阶段定位。实测样本校验 0 错误，保留 2 项 Q209 警告 | P08 用真实新品与邮件复核卡片 |
| 2026-12-24 | Q322 · [Skill](skills/marketing-calendar/SKILL.md) 及规则明确英文在阶段 09 定稿，字符检查移入阶段 10。移除子活动条件段并重渲染[示例](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/a7eaefc45306d5de67f51132bdf7edd9043fbc0c/examples/report.html)，JSON 未改 | 49 项测试通过。已验证非英文展示字段按路径报错。桌面与手机核对 6 个子活动，8 条说明保留在 JSON，40 项权益、317 行报价及链接不变。ZIP 试解压一致。实测校验 0 错误，原有 2 项 Q209 警告和人工 Q179 复核项仍保留 | P08 补验真实邮件和新品，重点核对标题原文及英文展示 |
| 2026-12-24 | Q321 · 按用户截图纠正英文展示。移除重复折扣说明及主活动独立条款，保留简短子活动限制。更新 [Skill](skills/marketing-calendar/SKILL.md)、渲染前检查与[报告](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/9ccb5e9179b828230eac9d8328ef506f9cd16269/examples/report.html) | 46 项离线测试通过。桌面及手机检查 7 张活动卡、6 场子促、40 个权益和 317 行价格链接。381 条证据、288 条报价不变，ZIP 试解压及重渲染一致。自动校验 0 错误、2 个既有 Q209 警告，另保留 Q179 人工警告 | P08 补验真实邮件和新品，复核原始字段及英文展示 |
| 2026-12-24 | P05–P06 · 按截图制作[跨月时间轴示意](prototypes/campaign-timeline/index.html)，正式模板、渲染脚本与实测样本未改动 | Chromium 核对 20 种宽度下的标签、拖动与点击区分、触控滑动、键盘切月、23 列灰色日期与跨月活动边界。14 项现有渲染测试通过 | 等用户确认示意，再修改正式模板与渲染器并补充回归测试 |
| 2026-12-24 | P05–P07 · Q319–Q320。将 12 阶段指南、确定性校验、正式模板与渲染器整合。用 [EcoFlow 实测 JSON](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/6ce979bdd9f86221613623902554cf9751a59670/examples/result.json) 核对 18 个历史布局，补入 368 个官网链接并生成[报告](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/6ce979bdd9f86221613623902554cf9751a59670/examples/report.html) | 43 项离线测试及 V01–V35 符合预期。实测数据自动检查 0 错误、2 个 Q209 警告，人工保留 Q179 警告。桌面、手机核对 317 行报价和链接，ZIP 解压一致。未补采受限邮件或虚构新品 | P08 补验真实邮件、新品，再验证其他品牌与行业 |
| 2026-12-24 | Q318 选 B。将 [EcoFlow 实测数据](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/85b44ebc7819fc5d246855a2f4bb655d9a3bb3cd/examples/result.json) 设为唯一报告样本，更新取证和验收示例，历史案例固定到原提交 | 与已验收 JSON 一致，结构与引用复核通过，保留 Q179、Q209 共 3 项警告。未加入模拟新品或邮件，未改脚本或模板 | Q319 讨论报告首屏，真实新品及邮件待补验 |
| 2026-12-24 | P08 · Q317 选 A。[EcoFlow 美国站 2026 年 1 月首测](tests/ecoflow-us-2026-01-p08.md)独立命中 6/6，核对 381 条证据、288 条报价。仅新增测试记录并更新进度 | JSON 校验 0 错误、3 警告，部分 ZIP 试解压一致。未确认新品发布。Milled 要求注册，邮件数量和关联准确率未知。未生成 HTML | Q318 确认邮件补测与模板设计的先后 |
| 2026-12-24 | P07 · Q226–Q316。整合入口、四份执行指南和版本变更记录，更新取证与验收链接。`0.1.0-alpha.1`，正式结构不变 | 核对 91 个新编号、12 阶段、5 段相互引用的 JSON 示例、文档链接及 Q209 正反例。10 项虚构场景推演符合预期。Q86–Q94 原文缺失，未在线采集、渲染或打包，未改脚本 | P08 · EcoFlow 美国站 2026 年 1 月真实取证与 JSON 验收 |
| 2026-12-24 | P05–P06 · 按用户截图在 New Release 下方新增项目与作者署名链接，商品区隐藏 Flash Sale 时间，重新生成 EcoFlow 示例，原始 JSON 未改动 | 13 项测试通过。桌面和手机核对页脚、4 条子活动档期与 262 行商品名称、价格及链接，确认截图中的两行时间已隐藏。另验证多轮报价与非时间条件保留 | P07 完善 Skill 流程和失败处理 |
| 2026-12-24 | 按用户要求将 EcoFlow 美国站 2026 年 1 月设为唯一演示，统一使用 [result.json](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/e3eb1f5eba78affaba4fe7720b089b61e097d9d5/examples/result.json) 与 [report.html](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/e3eb1f5eba78affaba4fe7720b089b61e097d9d5/examples/report.html)，移除虚构数据、旧图标及重复试排。商品可选 `url` 保留样本已有直链，校验案例脱离原虚构数据 | Schema 和 12 项渲染测试通过。核对 6 个主活动、4 个子活动、42 个商品板块、262 个价格位置。桌面和手机的名称、价格、起价标记、250 条商品链接与 12 个快照链接均与原样本一致。未逐一访问外链，官网仅覆盖选定快照，邮件未采集 | P07 完善 Skill 流程，P08 单独验收全月发现与邮件 |
| 2026-12-24 | P05–P06 · 品牌名左侧增加 Logo，原虚构品牌使用示例图标，EcoFlow 使用美国站官方图标。支持本地 `--logo`，无匹配图标时显示品牌名首字，未修改 JSON 规范 | 11 项渲染测试通过。浏览器覆盖 320–1440 像素间 8 种宽度，验证两份报告的页头布局、离线图片、缺图回退及活动和新品卡片。其他品牌需提供对应素材 | P07 完善 Skill 流程和失败处理 |
| 2026-12-24 | P05–P06 · 按用户截图移除邮件标题下方的简介及其样式，重新生成示例报告，清理 EcoFlow 试排中的同一段代码 | 8 项渲染测试通过。桌面与手机核对活动、新品的关联邮件及全部邮件，标题、分类、时间和已有链接保留，简介不显示。原始 JSON 未改动 | P07 完善 Skill 流程和失败处理 |
| 2026-12-24 | P05–P06 · 按用户确认的版式提取单一数据占位模板，用 Python 标准库生成当时的虚构示例报告，补充使用说明和回归测试 | 示例通过 Draft 2020-12 Schema 校验，8 项渲染测试通过。临时浏览器测试核对桌面及手机交互、11 条不同报价、10 个阶段节点、4 封邮件和外链地址。四个桌面视图与确认版截图一致。未访问虚构外链，真实数据验收留至 P08 | P07 补全 Skill 流程和失败处理 |
| 2026-12-24 | P05 · 两份 HTML 同步移除外链箭头、补充快照入口和周月筛选，改用完整采集范围及逐项折叠的 Benefits | 临时浏览器检查覆盖 320、390、768、1024、1440 像素及单日、跨月和跨年区间。核对 54 项权益、EcoFlow 262 个报价位置、虚构示例 11 条不同报价、商品与邮件链接及新品节点。两份内嵌数据均未改动 | 核对新版卡片与商品分组，版式确认后提取模板 |
| 2026-12-24 | P05 · 用 6 组指定的 EcoFlow 历史快照输出美国站 1 月试排，保留原有虚构示例 | 12 份回放可读。临时脚本核对 6 个主活动、4 条子活动、42 个板块、262 个报价位置，250 个商品直链和 12 个活动快照回退链接。320、390、768、1024、1440 像素下卡片、折叠、报价和周月切换通过。未逐个访问当前商品页，未核验全月覆盖，不计 P08 | 对照两个版本确认长列表、商品链接和空时间轴的处理 |
| 2026-12-24 | P05 · 确认邮件位于右侧窗口下方（现归入 Q319）。原型试排分层活动卡片、纵向新品阶段和关联邮件，可切换全部邮件 | 临时浏览器测试通过 320、390、768、1024、1440 像素宽度。核对 3 个主活动、2 个新品、10 个阶段、11 条报价、4 封邮件的关联和链接，以及缺失值、空列表、跳转、折叠、周月切换。邮件价格未混入官网字段。示例外链为虚构地址，未测试真实页面 | 确认卡片层级、邮件字段和全部邮件入口，继续核对商品链接 |
| 2026-12-24 | P05 · 记录首批字段选择，以 Taste Skill 2.6 制作离线甘特图原型，内嵌示例 JSON 和 Instrument Sans 字体及许可 | 临时浏览器检查覆盖 320、390、768、1024、1440 像素及周、月切换，10 个阶段均能定位。桌面和手机核对 3 个主活动、2 个新品、2 个子活动、11 条报价及证据地址。虚构外链未实测，未开发正式模板和 Python 脚本 | 确认卡片版式、商品链接和邮件范围 |
| 2026-12-24 | P04 · Q175–Q225。新增[校验指南](skills/marketing-calendar/references/validation-rules.md)和[案例](tests/validation-cases.md)，更新 `0.6.0-draft` 结构、示例及相关指南 | 临时用 Ajv 8 验证结构，91 个正例通过，231 个反例被拒绝。复核 161 个跨记录场景和 V01–V35 的预期。旧版仅改版本号被拒，转换后通过。示例 11 条报价与来源一致，5 项日期比较因缺端点跳过。未开发项目脚本，真实采集留待 P08 | P05 · Q226 确定邮件展示位置 |
| 2026-12-24 | Q127–Q174。结果格式更新至 `0.5.0-draft`，增加邮件和分来源覆盖，取消邮件摘要。同步示例、指南及入口 | 临时使用 Ajv 8 和 ajv-formats 按 Draft 2020-12 核对，60 个结构正例通过，168 个反例被拒绝。复核示例关联、时区、排序、缺口与官网数据。未改项目脚本，未联网实测邮件 | P04 · 讨论跨记录校验 |
| 2026-12-24 | 将 Q95–Q126 写入 [Milled 指南](skills/marketing-calendar/references/milled-guide.md)，确认 Q43 继续生效 | 核对 32 项决定、M01–M06、文档链接及两份规则、Wayback 指南和 Skill 入口。仅更新文档，未实测 Milled，未改数据结构或脚本 | P03 · Q127 讨论邮件存放位置 |
| 2026-12-23 | 确认 P01–P09 开发顺序、验收标准及三轮实测范围。计划将邮件关联到促销与新品发布 | 已核对计划、待定问题及文档链接。仅更新进度，Q43 与现行 Schema 保持不变，未运行功能测试 | P01 · 从 Q95 讨论 Milled 采集规则 |
| 2026-12-23 | 删除 `wayback.py` 和 `milled.py` 两个占位文件，保留取证指南与邮件边界规则 | 检查仓库引用和文档链接。未改校验、渲染脚本及 HTML，尚无可运行的校验与渲染测试 | 04 · 按指南复核 EcoFlow 样本 |
| 2026-12-23 | 取消固定采集脚本依赖，按[首次加入版本](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/3650f3257cf059638e5159b208437c6e2700a63a/skills/marketing-calendar/scripts/wayback.py)恢复占位文件。移除专用依赖和测试，保留历史对照样本 | 核对占位文件与初版一致，检查入口、命令引用和文档链接。未重跑在线调研 | 04 · 按指南复核 EcoFlow 样本 |
| 2026-12-23 | 按 Q80–Q85 实现 [wayback.py](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/10486e7e41bd4957f93c185e8f2dad0774b74819/skills/marketing-calendar/scripts/wayback.py) V0.1–V0.3，加入依赖、命令、精简样本和[实测记录](tests/ecoflow-us-2026-01.md) | 19 项离线测试通过。EcoFlow 美国站 1 月 125 条有效首页回放覆盖 26 天。10 个候选页，6 个对照全命中。目录与站点地图仍有缺口，未改 HTML | 04 · V0.4 取证并复查目录缺口 |
| 2026-12-23 | 将 Q68–Q79 写入[取证指南](skills/marketing-calendar/references/wayback-guide.md)，更新 Schema 和[示例](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/7938b9c5800a76541adc33eaf5a7c07d5bb8ef12/examples/result.json)，增加可选补充布局 | 本地 Test-Json 通过 17 个正例并拒绝 54 个反例。示例另通过 340 项检查，8 个错误变体均检出。未实测官网采集，未改 HTML | 04 · 实现并验证 wayback.py |
| 2026-12-23 | 用 Q44–Q67 更新[结果规范](skills/marketing-calendar/schemas/result.schema.json)与[示例](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/dc37fbd9d5e53fe6ea0dec92b287e30ebde59829/examples/result.json)，两条时间轴共用证据索引 | 本地 Test-Json 通过 12 个正例并拒绝 42 个反例。另对示例做了 241 项检查。仓库校验脚本仍待实现，未改 HTML | 04 · 官网历史快照取证 |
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
