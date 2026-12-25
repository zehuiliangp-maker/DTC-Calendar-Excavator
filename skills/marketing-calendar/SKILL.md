---
name: marketing-calendar
description: 调研或还原 DTC 品牌独立站的历史营销日历、促销档期、黑五活动、新品发布或营销节奏。按市场核对 Wayback 官网快照，询问是否通过 Agent 浏览器登录 Milled 采集并关联营销邮件。也可继续已有调研、校验 result.json 或生成离线 HTML 报告。
---

# 品牌营销日历调研

| skill_version | schema_version | rules_revision |
| --- | --- | --- |
| `0.1.0-alpha.9` | `0.7.0-draft` | `Q1-Q329` |

**Q324–Q327 · 权益整理。** 按[Benefit Guide](references/benefit-guide.md)从完整证据还原每套可独立解释的玩法。同场去重，跨场对照但不借用条件。先确定奖励和限制，再写英文标题。通用用券条款和单纯批量起价另列。

**Q328 · 开始调研时询问是否采集邮件（取代 Q323）。** 常规和深度调研都要确认。已明确选择或同一任务断点中已有选择时不重复问。未同意前不访问 Milled。只校验、渲染或直接复用结果时不询问、不登录。

> 是否同时采集品牌营销邮件？选择“是”需要在 Agent 浏览器中登录 Milled，可查日期取决于账号权限。选择“否”则只调研官网。

- **选择采集时**，按[工具策略](references/tool-strategy.md)复用 Agent 浏览器中的 Milled 会话。未登录时请用户在该浏览器手动登录或选择跳过。登录期间暂停操作该浏览器，官网调研可独立继续。登录后按 [Milled 指南](references/milled-guide.md)反馈品牌市场、账号可查范围、实际筛选结果和未覆盖区间。
- **选择不采集或跳过登录时**，跳过 07、08，05、06 完成后进入 09。新任务写 `emails: []` 和 `coverage.milled: {"status":"not_run","gaps":[]}`，发送量未知。保留已有邮件和真实覆盖记录。已尝试采集但受限或失败要按实际情况记缺口。

**Q329 · 先汇总各档案索引，再核实独立发送。** 用户暂停邮件采集后保留断点，明确要求恢复前不检查会话、不发起请求。仅用现有文件离线分组不会恢复采集。分组只安排核查顺序，不决定收录、关联或覆盖。

## 选择起点

- **新调研** 从 01 开始。提取品牌与目标市场、日期范围、调研深度和邮件选择，已知项直接采用。一次问清缺失或有歧义的项，不默认深度。常规调研看每日首尾、变化和档期边界，深度调研看全部相关不同版本。用户要求“还原 EcoFlow 美国站 2026 年 1 月的营销节奏”只需合并询问深度和是否采集邮件。
- **继续或更新** 先读[任务管理](references/task-management.md)和本次运行的 `working/progress.json`。核对参数和文件后从断点继续，用户取消的任务须明确要求恢复。已有完整任务时按指示复用、增量更新或全量重调。版本有变化时查[变更记录](references/changelog.md)。
- **已有 JSON** 只需校验或生成报告时，检查本地能力后从 10 开始。读文件内的品牌、市场和日期，深度未知时注明未做的截图检查。只校验则止于 10，只生成报告则核对 11 后交付所需文件。同一份 JSON 已通过含 Q322 的验收且仅改版式时可从 11 开始。不要重复采集或静默改写输入。原样校验或渲染仍支持 `0.6.0-draft`。需要整理旧权益时按[版本迁移](references/changelog.md)复核官网证据，在副本上操作。

**取证边界。** 按市场当地日期处理。独立判断官网促销和新品，禁用邮件补官网事实。每封邮件最多指向一个 L1 和一个新品，期内两者可都为空。保留原文、来源和缺口。价格只取官网活动页明示值，不推算到手价。

**执行边界。** 每份结果只含一个品牌和市场。按用户指定组合拆任务，可并行时独立执行，单项故障仅影响依赖项。按市场当地日将官网初始检索范围向两端各扩 7 天，跨界定向追溯，结果仍用原调研期。技术失败、未执行、查无匹配分别记录。

## 如何执行

只读当前步骤所需的指南和字段。原始页面及索引缓存在本地，每批结束、阶段转换或中断前更新进度与恢复点。上下文不足时缩小批次，保持检索范围。

### 确认任务

| 阶段与目标 | 前置与必读指南 | 动作与输出 | 完成条件及异常处理 |
| --- | --- | --- | --- |
| 01 需求确认 | 收到调研请求，读[任务管理](references/task-management.md)的输入规则 | 提取已知项，确认日期、品牌和市场组合、深度及是否采集邮件 | 按 Q328 记录选择。冲突只阻塞相关任务 |
| 02 环境检查 | 可与 01 并行，读[工具策略](references/tool-strategy.md) | 轻量检查访问、存储、验证与协作能力，用户同意采集且未暂停时检查 Milled 登录及权限 | 登录等待只影响邮件工作。安装依赖前先获同意 |
| 03 任务初始化 | 01 已确认、02 基础检查完成，读[任务管理](references/task-management.md)及[数据管理](references/data-management.md) | 核实历史官网和时区，核对旧任务，分配任务、缓存和工作目录 | 每项有明确范围、执行者与恢复点。已有完整结果时按用户选择处理 |

### 官网调研与可选邮件调研

| 阶段与目标 | 前置与必读指南 | 动作与输出 | 完成条件及异常处理 |
| --- | --- | --- | --- |
| 04 官网取证 | 03，读[Wayback](references/wayback-guide.md)、[工具策略](references/tool-strategy.md)和[权益 B01–B02](references/benefit-guide.md) | 查询扩展窗口，筛选、回放快照，保存完整规则、残片和逐项证据 | 规定范围已查或缺口已定位。失败与无存档分开记 |
| 05 促销分析 | 04 已核实的批次可先处理，读[活动识别](references/campaign-rules.md)、[证据采纳](references/decision-rules.md)和[权益 B03–B07](references/benefit-guide.md) | 识别 L1、L2、L3，逐场拆合玩法，整理档期、布局、报价及取舍 | 04 收尾且各场依据可追溯。冲突保留候选 |
| 06 新品分析 | 同样依赖 04，可与 05 并行，读[活动识别](references/campaign-rules.md)和[结果规范](schemas/result.schema.json) | 按系列、型号和阶段整理发布，核对配套促销 | 官网分析结束，双向关联已核对。查无新品也记录空结果 |
| 07 邮件采集（可选） | 用户选择采集、未暂停且 05、06 完成，读[Milled 指南](references/milled-guide.md)及[工具策略](references/tool-strategy.md) | 登录后核对市场、可查日期及实际筛选。汇总全部匹配档案的可查索引，按 Q329 在同一品牌和市场内按列表日和原题预分组。先查已有证据或代表，再逐行核实是否同一次发送 | 留存每个来源、判定依据、分页断点和缺口。只读代表不得视为查全。即使官网无活动也要查 |
| 08 邮件关联与收录（可选） | 07 之后读[Milled 指南](references/milled-guide.md)的关联与收录规则 | 对已确认的每次独立发送分别匹配主促和新品，核对边界并判定收录。深度调研仅为每次收录的发送保存一张完整长图，常规不截图 | 不强配。双关联只计一封。缺图记单封缺口。确无待关联、筛选或补图的记录时可跳过 |

### 组装、验收与交付

**Q322 · 生成 `result.json` 时定稿英文。** 除按 Q328 保留原文的邮件标题外，HTML 展示文字均用英文，包括折叠内容、链接文字和悬浮提示。按[展示字段规则](references/data-management.md#q322)在阶段 09 写好，阶段 10 逐项复核。发现问题回到数据阶段修正。`render.py` 只负责渲染，不翻译、不总结、不改写或补充文案。原始证据及不展示的内部记录保留原文。

| 阶段与目标 | 前置与必读指南 | 动作与输出 | 完成条件及异常处理 |
| --- | --- | --- | --- |
| 09 数据合并 | 05、06 完成，07、08 已跳过或结束，读[数据管理](references/data-management.md)、[结果规范](schemas/result.schema.json)和[权益 B08–B12](references/benefit-guide.md) | 只读有效批次，查重、拆分、编号，按类型跨场查漏，定稿标题和分组，更新映射和引用 | 七个顶层字段齐备，展示文字已按 Q322、Q328 定稿，临时 ID 只留在工作文件。冲突回查来源 |
| 10 校验与复核 | 09 或已有 JSON，读[结果规范](schemas/result.schema.json)、[跨记录校验](references/validation-rules.md)、[权益 B13–B14](references/benefit-guide.md)及[验收要求](references/delivery-guide.md) | 逐项双向核对权益与证据，核对截图，运行 [validate.py](scripts/validate.py)，复查展示文字、来源、商品身份及取舍并保存清单 | 有 Error 或必要检查未完成时暂停正式交付。Warning 复核后可交付 |
| 11 报告生成 | 10 通过，读[交付指南](references/delivery-guide.md) | 仅用 [render.py](scripts/render.py) 和[正式模板](assets/report-template.html)从同版 JSON 生成离线 HTML，禁止自行增加页面元素 | 按 Q321、Q322、Q327、Q328 离线核对英文、分组、券条款、商品起价和 Emails 三种展示结果。Subcampaigns 保留子活动名称、链接和档期，不展示子活动条件段。生成失败时按 Q290 处理 |
| 12 交付归档 | 10 通过，11 有结果，读[交付指南](references/delivery-guide.md) | 核对资源及入口，按任务打包、汇报、归档 | 两份正式文件和配套资源验收完成才结案。HTML 失败时只交合格 JSON 及配套证据，继续记录未交项 |

**Q328 · 离线卡片。** 活动卡片的 Benefits、Products 和 Emails 同级，每次打开均默认收起。新品卡片同样提供默认收起的 Emails。展开后按[交付指南](references/delivery-guide.md)仅显示已关联邮件的发送时间和原始标题，点击标题查看原文，若无关联且 `coverage.milled.status` 为 `complete` 或 `no_matches`，显示 `No Record on Milled`，其余无关联情况只显示 `View Emails on Milled` 链接。市场及权限说明在对话中反馈。

### 本地执行

在本 Skill 目录运行。阶段 07 可按[索引格式](references/milled-guide.md#离线核验计划)用 [plan_milled.py](scripts/plan_milled.py) 生成本地核验计划。离线工具不登录、不改原始索引，分组结果只留在工作区。

```sh
python3 scripts/plan_milled.py /path/to/milled-index.csv -o /path/to/working/milled/plan.json
```

校验或渲染时替换为本次交付目录中的实际路径。按实际深度选择 `standard` 或 `deep`，读取来源不明的现有文件时可省略该选项。

```sh
python3 scripts/validate.py /path/to/result.json --depth standard
```

自动校验只处理确定性规则。依[验收指南](references/delivery-guide.md)复核原文及警告后再运行以下命令。

```sh
python3 scripts/render.py /path/to/result.json
```

渲染只用 Python 标准库，默认生成同目录的 `report.html`。校验依赖见[工具策略](references/tool-strategy.md)。本次调研的数据源均无法取得有效结果时保存断点并说明原因，暂缓正式报告。部分受限可保留已核实数据，明确告知缺口。按 Q328 跳过邮件不影响官网结果交付。已验收的 JSON 若仅缺渲染能力，先交 JSON 与所引截图，标明部分交付并保留补生成任务。

## 交接与纠错

- 每个任务跟踪执行、校验、交付三种状态，数据源覆盖另记。只安装 Skill 时，仓库根目录下的示例和测试案例可选读，不影响执行。阶段间的依赖、暂停、跳过和回退见[任务管理](references/task-management.md)。
- 只在关键节点和重大异常汇报。报实际完成量与已知总量，不估算整体百分比。用户预览时标出暂定判断，默认继续。
- 调整范围或修订证据后，按[数据管理](references/data-management.md)追踪影响。处理受影响的批次，再做全量校验。保留旧版正式结果。
