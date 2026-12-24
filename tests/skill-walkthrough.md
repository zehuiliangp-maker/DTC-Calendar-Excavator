# Skill 验收记录

## 0.1.0-alpha.7 · Q324–Q327 权益整理

按[权益整理指南](../skills/marketing-calendar/references/benefit-guide.md)从取证推演到交付。下表为独立的模拟输入。每次先核对归属和数量，再检查展开文案及证据，不用预期数量倒推合并。

| 阶段 | 输入 | 预期 |
| --- | --- | --- |
| 04 → 05 · 残句 | 同场同版的手机端只显示 “Subscribe to save…”，桌面端同一表单写 “Subscribe to save 15% on your first order of $100 or more” | 一项订阅权益。主证据引用完整表单，保留首次下单和至少 $100 两个条件。若完整表单来自另一场，不能借用金额、门槛或折扣 |
| 05 · 件数门槛 | 同场有“配件八折”与“同单买两件指定配件减 8%”两个独立规则，没有最高宣传折扣 | 前者按 Q30 仅记品类范围。后者按 Q324 用 `quantity_discount` 保留件数、范围和 8%。不补写 `max_discount`，不推断叠加 |
| 09 · 跨场对照 | A 场好友首购超过 $299，推荐人获 100 积分。B 场好友注册，推荐人即获 100 积分 | 各留一项 `referral`，标题明确各自触发条件。A 场正好 $299 不达标，B 场不补 A 场门槛 |
| 09 → 10 · 移出与追溯 | 一项抽奖含实物和券，各有期限。另有通用每单一券规则及商品卡批量价 $359 起 | 一项 L3，逐奖项标明期限。通用券限制归 `coupon_terms`，单独的批量起价归 `bulk_prices[]`。若报价已标明同一批量起价，不重复收录。重排后回查全部引用和取舍路径 |
| 10 → 11 · 旧版重现 | 用户只要求校验和渲染一份 `0.6.0-draft` 结果 | 使用旧版字段与标题逻辑，不强制迁移或修改输入。升级新规则需回查证据，不能只替换版本号 |

## 0.1.0-alpha.6 · Q323 默认跳过邮件采集与关联

按[入口](../skills/marketing-calendar/SKILL.md)、[进度示例](../skills/marketing-calendar/references/task-management.md)和[合并规则](../skills/marketing-calendar/references/data-management.md)核对以下场景。下方 alpha.1 的邮件处理仅记录当时的行为。

| 场景 | 预期 |
| --- | --- |
| 常规、深度或从常规升级为深度 | 无需询问是否采集邮件或要求登录。02 不探测 Milled，07、08 为 `skipped`，不读取邮件指南、请求档案或保存邮件长截图。05、06 后直接进入 09，写 `emails: []`、`coverage.milled: {"status":"not_run","gaps":[]}`，发送量未知，不影响校验交付 |
| 旧任务下一步为自动重试 Milled 或等待登录 | 续调时移除过期待办，保留已有邮件、访问受限记录及缺口，不重试。仅重渲染已验收 JSON 时也不采集或重写数据 |
| 活动、新品卡片 | 无论有无邮件记录，底部只显示 `View Emails on Milled`，离线核对品牌关键词、市场及记录自身档期。用户点击才打开查询页，不将同期结果认作已关联的邮件 |
| 用户明确要求采集邮件 | 按官网独立取证、07 采集、08 关联的原顺序执行，沿用邮件指南和访问限制。未执行与查无匹配、访问受限分别记录 |

## 0.1.0-alpha.1 · 历史验收

**2026-12-24 · Q316**　按[12 阶段入口](../skills/marketing-calendar/SKILL.md)检查指南，使用虚构品牌 Example Power 演练。下表记录人工推演的输入、检查点和实际判断。JSON 示例、引用、数字及同轮冲突另用临时离线工具复核。没有访问品牌、Wayback 或 Milled，未制作真实报告、截图或交付包。阶段 11、12 的完整交付仅为模拟条件。

### 静态检查

| 范围 | 核对结果 |
| --- | --- |
| Q1–Q43 | [场次和阶段](../skills/marketing-calendar/references/campaign-rules.md)与[证据采纳](../skills/marketing-calendar/references/decision-rules.md)分别维护，Q43、Q126 均禁止邮件补写官网字段 |
| Q44–Q79 | 对照[结果规范](../skills/marketing-calendar/schemas/result.schema.json)、[本轮演练使用的历史输入](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/03fc27e952eca47c2d98fe5d2ad7ee0b11abbdce/examples/result.json)及[官网取证](../skills/marketing-calendar/references/wayback-guide.md)。Q52 的官网缺口由 `coverage.wayback` 承载。Q59、Q61 在既有规范中按 Q55–Q62 成组说明，未推定单题原文 |
| Q80–Q94 | Q80–Q85 的有效方法已转入[工具策略](../skills/marketing-calendar/references/tool-strategy.md)。Q86–Q94 仅见开发计划中的范围引用，缺逐项依据。本段无法宣称全部核实 |
| Q95–Q225 | [邮件](../skills/marketing-calendar/references/milled-guide.md)与[跨记录校验](../skills/marketing-calendar/references/validation-rules.md)对齐。Q152 覆盖 Q116，不生成摘要。已澄清邮件数据写入 JSON 与整体双文件交付的区别，共享访问重试额度 |
| Q226–Q316 | 91 个编号均能在四份执行指南和[变更记录](../skills/marketing-calendar/references/changelog.md)定位。核对入口版本、分阶段必读文档、相对链接、状态枚举、依赖条件及五段工作 JSON，不改变正式 Schema |
| 执行顺序 | 01 与 02 可并行，05、06 先处理 04 的已知批次，07 须等官网独立判断。08 有条件跳过，09 合并，10 不可免验，11 失败仍可在 12 部分交付。恢复时只读交接列出的必要材料 |

### 十个独立场景

按 [任务管理](../skills/marketing-calendar/references/task-management.md)、[数据管理](../skills/marketing-calendar/references/data-management.md)、[工具策略](../skills/marketing-calendar/references/tool-strategy.md)和[验收与交付](../skills/marketing-calendar/references/delivery-guide.md)核对。每行从独立副本开始。实操时用真实证据替换虚构输入。

| 编号 | 输入或操作 | 推演结果与复核点 |
| --- | --- | --- |
| S01 单品牌 | Example Power 美国站，2026 年 1 月，常规。用已有 `Q1-Q225` 示例模拟完成取证后合并 | 先判断两条官网时间轴，后处理邮件。L1、L2、L3 分别 3、2、5 项，2 次发布含 10 个阶段，共 11 条报价。4 封邮件有 3 封已关联，M002 双关联只算一次，M003 期内未关联仍保留。两源覆盖均为 `partial`。当前缺模板，进入 S10 |
| S02 并行调度 | 明确要求 3 个品牌、3 个市场的全部组合，其中一个任务失败 | 9 个独立任务、9 个缓存范围。保存失败项及恢复点，剩下 8 项可继续。无子 Agent 时串行。同一市场若又要重叠日期，已验证的共享原文只取一次 |
| S03 输入不完整 | 只给品牌。另试只缺深度，以及指定德国但给美国站 | 首次一起补问市场、日期、深度。第二种只补深度。冲突时列出核实过的候选等用户选择，不替换市场 |
| S04 恢复与复用 | 未完成任务参数一致，只有一份缓存损坏。再分别模拟暂停、取消和已完成 | 补该资源及其依赖，保留其他成果。暂停待继续，取消须明确要求恢复。已完成且未指明处理方式时提供复用、增量、全量三种选择 |
| S05 升级深度 | 相同参数从常规改为深度 | 保留原版，新建运行目录。重新核对当地 2025-12-25 至 2026-02-07 检索窗口和边界，补查全部相关不同版本。深度邮件默认每批 5 封并核对完整长截图。结合全部证据重判并全量校验 |
| S06 访问异常 | 模拟超时、503、超时、成功，再分别试 429、拒绝页和连续故障 | 请求起点为第 0、5、20、65 秒。HTTP 200 的拒绝页按访问受限处理。有 `Retry-After: 120` 至少等 120 秒。没有提示的连续限流累计等 840 秒，影响共享额度的任务。5 个不同请求各耗尽重试才暂停该源，5 分钟后测试，失败再等 15 分钟。其他来源继续 |
| S07 上下文交接 | 读指南中 `progress.json` 及两份批次示例，随后核对 09 的索引和映射 | 05 已结束，下一步 06。读指定指南和两份有效文件。活动 `CAM-B001-001` 的起日来自 `EVD-B001-001`，不能据此推断有新品。09 才生成索引与映射，最终 `C01.start.evidence_id` 为 `E01` |
| S08 校验与返工 | 在副本中将 1 月 8 日 P03 的 949 美元报价从 F02 改到 F01，参见[案例 V23](validation-cases.md) | 结构仍合法，Q209 检出与 999 美元冲突。回查 E17，恢复 F02 后全量复验通过。仅修订有效批次，更新 09，重跑 10，旧 11、12 结论失效。另模拟三轮仍错误，停止自动修正，校验 `failed`，不交付 |
| S09 部分任务失败 | 假设报告生成和传输能力就绪，9 项中 7 项通过、2 项失败 | 按任务给出 7 组 JSON、HTML 和 ZIP 入口。9 项总览均有状态，失败项保留恢复点，未知数量不填零，不泄露内部资料 |
| S10 报告不可用 | 假设 JSON 校验无错误或警告且已交付，模板仍占位，暂无其他可执行工作 | `task_status=blocked`、`validation_status=passed`、`delivery_status=partial`。说明缺 HTML 与完整包。后续确认同一已验收版本，补做 11、12，检查离线可读、相对路径、内容一致、试解压和交付入口后才可结案 |

**结论**　10 项模拟的判定符合已确认规则。号码追溯缺口独立保留。后续真实数据的命中、耗时和未验收范围见 [EcoFlow 首测记录](ecoflow-us-2026-01-p08.md)。
