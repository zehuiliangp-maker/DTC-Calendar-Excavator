# 验收、交付与归档

对每个品牌和市场独立执行阶段 10–12。主 Agent 从子任务回传的位置读取当前有效版本，独立作出验收结论。单 Agent 执行时也要把整理、修正与复核分开。工作文件见[数据管理](data-management.md)，状态值和回退条件见[任务管理](task-management.md)。

**Q320 · 验收范围。** 用[校验脚本](../scripts/validate.py)检查确定性约束，再由 Agent 审核证据和业务含义。按[工具策略](tool-strategy.md)处理运行环境缺失。用户仅提供 JSON 要求转换时，核查结构、跨记录关系和可用证据，明确告知无法独立复核的范围。只将转换结果作为原文件的可视化，不能据此宣称重新完成调研。

## 10 · 审核候选结果

### 全量校验与原始证据复核

**Q249、Q269**　先核对任务参数和版本。恢复旧任务时按[变更记录](changelog.md)核实兼容性。以最终编号和引用生成的完整候选文件为准。校验清单、样本和进度保留在 `working/`，不写入正式 JSON。

将候选 JSON 与引用的截图放在同一交付目录结构中，运行[入口](../SKILL.md)的校验命令。追加 `--json` 时标准输出为结构化清单，可另存到工作目录。退出码 0 表示自动检查未发现错误，1 表示输入或跨记录错误，2 表示参数、读文件或运行环境问题。自动检查未通过时不要继续渲染。若修订了原始结果，重新执行整份校验。

| 检查对象 | 操作 |
| --- | --- |
| 文件与结构 | 用现有工具完整解析 JSON，以兼容 Draft 2020-12 的工具按[结果规范](../schemas/result.schema.json)校验整份文件。逐批验证片段无法证明顶层约束成立 |
| 全部记录 | 按[跨记录校验指南](validation-rules.md)建立全局 ID 索引。分批核对每一条引用、证据、活动层级、新品关联、日期、商品位置与价格、邮件去重及关联、两类数据源的覆盖和缺口。核查跨批次关系，不能只比对同批数据 |
| 重点证据 | 对推定、计算、冲突字段和所有 Warning 逐项回到原始资料复核，核实市场、时点、适用对象、原值和采纳理由 |
| 普通记录的原始资料 | 按下列规则抽查。抽样只适用于回看普通记录的原文，不缩减前两项的范围 |

超出上下文容量时按完整索引分组，逐批记录已查规则、记录范围、异常和未查项。恢复后补齐未查项，最后核对全局范围。缺少日期端点等情况按 Q210 仅跳过无法判断的比较。工具受限导致的必要检查未执行，须明确标为待验证，不能判通过。

### 抽样、扩查与修正

**Q250、Q251**　分别统计 L1、L2、L3、新品发布、商品报价和正式邮件。每类先排除重点复核记录，剩余普通记录数为 N。取 10% 向上取整，最少 3 条、最多 20 条，少于 3 条全查，零条不抽。8 场主活动抽 3 场，56 项玩法抽 6 项，350 条报价抽 20 条。

尽量覆盖调研期前、中、后段。主活动兼顾不同月份、类型和时长，子活动兼顾不同主促和优惠形式，玩法兼顾类型、条件与有效期，新品兼顾系列与阶段。报价覆盖不同场次、板块、单机与套装、普通价与秒杀价。邮件覆盖不同发送时间、分类和关联状态。保留样本 ID 或所属记录与字段路径，便于再次核查。

1. **Q252 · 扩查。** 首次发现错误，先查同一规则或来源可能影响的记录。没有新错就修正并复核。再次发现同类错误，查全该类。涉及其他类型时一并扩查。范围无法确定时复核整个独立任务。扩查不受 20 条上限限制。
2. **Q253 · 退回。** 将记录 ID、字段路径、实际值、违反的规则、证据位置和扩查范围交给原负责人。主 Agent 负责重新验收。原负责人无法继续时，由其他 Agent 或主 Agent 接手。
3. **Q254 · 限次。** 同一错误最多修正三次。第一轮由原负责人修正，第二轮要求其重查原始证据和规则，第三轮由另一位独立 Agent 或主 Agent 接管。每轮按依赖关系更新受影响的批次、编号和引用，再对修订结果全量校验。第三轮仍有同一 Error，停止自动修正，记录未解决事项并报告用户。不得删去有效记录、虚构证据或降低标准来通过检查。Warning 不强制反复修正。

## 11 · 确认验收结果并生成报告

**Q321 · English only.** Use the [approved template](../assets/report-template.html) as the sole source of the report layout. Fill only its existing data, logo and link placeholders. Do not insert additional elements, notes, translations alongside the original, or custom scripts. Apply the same rule to previews.

- Write benefit names, terms and price qualifications in English. Keep eligibility rules for the main campaign, source excerpts, review notes and coverage gaps in the JSON. Preserve verbatim source fields. If an original field conflicts with English display, flag its path during review and keep the source intact.
- Check every card on desktop and mobile, including expanded sections, link labels and tooltips. Verify each discount appears once in its box. The renderer flags non-Latin text in display fields. Review English wording separately, including other languages written in Latin script.

**Q289、Q290、Q291**　每个任务固定交付 `result.json` 和 `report.html`。按下表处理单个任务，其他任务独立继续。校验状态、任务状态、交付状态分别记录在 `working/progress.json`。

| 验收情况 | 处理 |
| --- | --- |
| 必要校验已完成，无 Error | 无警告记 `passed`，有警告记 `passed_with_warnings`。合规的历史缺口可随结果交付，说明范围与局限。缺口本身不等于 Warning |
| 有 Error 或必要校验未完成 | 有 Error 时 `validation_status` 记 `failed`。必要检查仍有未执行项时列出待查范围。两种情况均暂缓正式交付 |
| 任务失败、暂停或取消 | 保留进度、缓存及原因。暂停或取消时不主动生成正式文件 |
| 两源均无法取得有效结果 | 保留失败原因与恢复位置，暂缓正式交付。已完成检索且未找到匹配记录属于有效空结果 |
| JSON 已通过并交付，HTML 生成失败 | 单独记录报告失败原因及补生成步骤，`delivery_status` 记 `partial`。没有其他可执行工作且等待解除阻塞时，`task_status` 记 `blocked`。不把失败报告列为可下载文件 |

只从通过验收的同一版 JSON 生成单文件离线报告。在 Skill 目录执行 `python3 scripts/render.py /path/to/result.json`。默认覆盖同目录的 `report.html`，保留原版时用 `-o` 指定新路径。优先使用[内置品牌图标](../assets/logos/)，可用 `--logo` 指定品牌官网或用户提供的本地 PNG、SVG、JPEG、WebP 图片。未匹配时显示品牌名称首字。报告内嵌字体、Logo 和完整 JSON，正式截图仍按相对路径随包提供。

若渲染能力缺失，按 Q290 先交付合格 JSON 和它引用的截图，说明仍欠 HTML。恢复时核对原 JSON 版本和验收结论仍有效，直接补生成报告，检查一致性后再完成打包与交付。若源数据已变更，先回到阶段 10。

## 12 · 整理资源、核验文件与交付

**Q294、Q295**　以虚构的 Example Power 美国站 2026 年 1 月常规调研为例，以下是两份文件均已生成时的目录示意。每次运行独立保存，ZIP 位于 `delivery/` 外。

```text
runs/ExamplePower/US/2026-01-01_2026-01-31/20260301T100000Z/
├── working/
├── delivery/
│   ├── result.json
│   ├── report.html
│   └── screenshots/banners/S01.png
└── ExamplePower_US_2026-01-01_2026-01-31.zip
```

阶段 10 核对路径前，按最终编号复制正式结果实际引用的截图，保留 JSON 所用相对路径。图中的 Banner 截图仅在实际取得时附上。常规调研不附邮件截图。深度调研另取完整长截图，如 `screenshots/emails/M001.png`，缺图按[Milled 指南](milled-guide.md)处理。HTML 单独移出目录后仍须能离线阅读。每个任务将 `delivery/` 的内容打成一个 ZIP。完整交付提供 JSON、HTML、ZIP 三个下载入口。

**Q296 · 发送前检查**

- JSON 可解析且与通过校验的版本一致。所有引用的截图均可打开，目录迁移后路径仍有效。
- **Q319** 断网单独打开 HTML。核对品牌、Logo、市场、原调研期、双时间轴和页脚链接。点开活动与新品卡片，检查子活动日期、阶段节点、可展开的权益和商品板块。Flash Sale 的时间保留在子活动，商品区只列轮次、商品、报价及非时间条件。商品链接优先使用同位置直链，缺失时回到报价或布局证据。核对右侧底部的关联邮件与全部邮件，只显示分类、发送时间及标题。核对内嵌 JSON 与验收版本一致。缺口、候选值和取舍在 JSON 中复查，局限在交付消息中说明，页面不加备注。访问外部来源需要联网。
- 试解压到新目录，核对文件清单及内容与正式版一致。排除原始网页、缓存、内部日志、进度、映射和中间数据。逐个检查下载入口指向当前任务的正确版本。
- 发现问题先修复受影响的环节，再复查。无需重复已验收且未受影响的取证工作。未验证的入口或功能应如实列出，不宣称完整交付。

**Q297、Q298 · 超出传输限制**　整包过大时，将两份完整正式文件放入 `report.zip`，截图按类型和大小分成可独立解压的包，如 `screenshots_banners.zip` 和 `screenshots_emails_001.zip`。将各包解到同一目录，复查原相对路径。提供全部包的入口。单个文件过大时依次尝试无损压缩、用户可直接访问的工作目录、环境支持的分卷压缩。分卷时给出全部分卷、排列顺序和恢复方法。使用第三方存储前须取得用户同意。仍无法交付时保留原件，列明限制和未交付项，不删数据、不降低画质、不改 JSON 结构、不破坏单文件 HTML。

### 汇报与归档

**Q292、Q293**　单任务在对话中写明品牌、市场、时间范围、深度、实际记录数量、校验结果、文件链接和局限。分别统计 L1、L2、L3、新品、正式邮件和已关联邮件。任一侧有关联就计入已关联邮件，同封两侧均有关联只算一次。未确认的线索不计入。统计不写入 JSON。

例如同一市场的四封正式邮件中，一封只关联主促，一封同时关联主促和新品，一封两侧都未关联，另一封只关联主促。应报「正式邮件 4 封，已关联 3 封」。

多个任务用一张总览表，每行列品牌、市场、主活动、子活动、新品、邮件数量和交付状态。按品牌及市场分别提供可用文件入口，集中列明缺口、警告、失败原因及后续处理。未查明的数量留作未知，不报零，不另作竞品对比。

**Q299**　完整交付并通过文件检查后，将任务及交付状态更新为 `completed`。在对应运行版本内完整归档 `working/`，长期保留进度、ID 映射、批次原件与全部修订、索引、证据关联、校验及修正记录。仅在用户主动要求时按[数据管理指南](data-management.md)检查引用并清理。部分交付保留恢复位置，待补齐后再结案。
