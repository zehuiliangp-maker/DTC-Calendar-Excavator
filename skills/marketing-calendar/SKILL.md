---
name: marketing-calendar
description: 调研或还原 DTC 品牌独立站的历史营销日历、促销档期、黑五活动、新品发布或营销节奏。按市场核对 Wayback 官网快照，生成可追溯的 JSON 和离线 HTML 报告。也可继续已有调研、校验或迁移 result.json。
---

# 品牌营销日历调研

| skill_version | schema_version | rules_revision |
| --- | --- | --- |
| `0.1.0-alpha.12` | `0.9.0-draft` | `Q1-Q331` |

**Q324–Q327 · 权益整理。** 按[Benefit Guide](references/benefit-guide.md)从完整证据还原每套可独立解释的玩法。同场去重，跨场对照但不借用条件。先确定奖励和限制，再写英文标题。通用用券条款和单纯批量起价另列。

**Q331 · 新品发布。** 按 [New Release Guide](references/new-release-guide.md) 逐型号核查预热、新品优惠和日常销售。阶段可跳过、重叠，购买与履约可回退。将阶段日期、计划、当日观察及缺口分开，禁止用快照首末日补齐发布区间。

**Q330 · 官网调研。** 按下表的 10 个阶段执行。仅用官网证据还原活动与新品。Milled 只作为报告中供用户点击的外部查询入口，调研、恢复、校验及渲染均不访问该站。

## 选择起点

- **新调研** 从 01 开始。提取品牌、目标市场、日期范围和调研深度，已知项直接采用。一次问清缺失或有歧义的项，不默认深度。常规调研看每日首尾、变化和档期边界，深度调研看全部相关不同版本。例如，用户要求“还原 EcoFlow 美国站 2026 年 1 月的营销节奏”时只需确认深度。
- **继续或更新** 先读[任务管理](references/task-management.md)和本次运行的 `working/progress.json`。核对参数和文件后从断点继续，用户取消的任务须明确要求恢复。已有完整任务时按指示复用、增量更新或全量重调。版本有变化时查[变更记录](references/changelog.md)。
- **已有 JSON** 先核对版本、品牌、市场和日期。旧文件按[版本迁移](references/changelog.md)生成副本。校验从 08 开始，只校验则止于 08。仅需报告且同一份当前版本 JSON 已通过验收时从 09 开始，按 10 核对交付。不要重复采集或静默改写输入。

**取证边界。** 按市场当地日期独立判断官网促销和新品。保留原文、来源和缺口。价格只取官网活动页明示值，不推算到手价。遵守 [Q43](references/decision-rules.md)，不用邮件补全官网事实。

**执行边界。** 每份结果只含一个品牌和市场。按用户指定组合拆任务，可并行时独立执行，单项故障仅影响依赖项。按市场当地日将官网初始检索范围向两端各扩 7 天，跨界定向追溯，结果仍用原调研期。技术失败、未执行、查无匹配分别记录。

## 如何执行

只读当前步骤所需的指南和字段。原始页面及索引缓存在本地，每批结束、阶段转换或中断前更新进度与恢复点。上下文不足时缩小批次，保持检索范围。

### 确认任务

| 阶段与目标 | 前置与必读指南 | 动作与输出 | 完成条件及异常处理 |
| --- | --- | --- | --- |
| 01 需求确认 | 收到调研请求，读[任务管理](references/task-management.md)的输入规则 | 确认品牌、市场、日期范围和调研深度 | 各项明确即可执行，冲突只阻塞相关任务 |
| 02 环境检查 | 可与 01 并行，读[工具策略](references/tool-strategy.md) | 轻量检查访问、存储、验证与协作能力 | 确认各项能力及替代方式。安装依赖前先获同意 |
| 03 任务初始化 | 01 已确认、02 基础检查完成，读[任务管理](references/task-management.md)及[数据管理](references/data-management.md) | 核实历史官网和时区，核对旧任务，分配任务、缓存和工作目录 | 每项有明确范围、执行者与恢复点。已有完整结果时按用户选择处理 |

### 官网调研

| 阶段与目标 | 前置与必读指南 | 动作与输出 | 完成条件及异常处理 |
| --- | --- | --- | --- |
| 04 官网取证 | 03，读[Wayback](references/wayback-guide.md)、[工具策略](references/tool-strategy.md)、[权益 B01–B02](references/benefit-guide.md)和[新品取证](references/new-release-guide.md#八步取证) | 查询扩展窗口，筛选、回放快照，保存完整规则、残片和逐项证据。按缺项[追查横幅原图、倒计时和搜索推荐](references/new-release-guide.md#官网横幅与配置补证) | 规定范围已查或缺口已定位。失败与无存档分开记 |
| 05 促销分析 | 04 已核实的批次可先处理，读[活动识别](references/campaign-rules.md)、[证据采纳](references/decision-rules.md)和[权益 B03–B07](references/benefit-guide.md) | 识别 L1、L2、L3，逐场拆合玩法，整理档期、布局、报价及取舍 | 04 收尾且各场依据可追溯。冲突保留候选 |
| 06 新品分析 | 同样依赖 04，可与 05 并行，读[新品指南](references/new-release-guide.md)、[活动识别](references/campaign-rules.md)和[结果规范](schemas/result.schema.json) | 按型号记录阶段、口号、权益、购买和履约。分开优惠截止、计时归零、配置与页面改价。缺证携字段与窗口回到 04，向 05 核对促销 | 完成三阶段复核，已保留观察及缺口。查无新品也记录空结果 |

### 组装、验收与交付

**Q322 · 生成 `result.json` 时定稿英文。** HTML 展示文字均用英文，包括折叠内容、链接文字和悬浮提示。按[展示字段规则](references/data-management.md#q322)在阶段 07 写好，阶段 08 逐项复核。发现问题回到数据阶段修正。`render.py` 只负责渲染，不翻译、不总结、不改写或补充文案。原始证据及不展示的内部记录保留原文。

| 阶段与目标 | 前置与必读指南 | 动作与输出 | 完成条件及异常处理 |
| --- | --- | --- | --- |
| 07 数据合并 | 05、06 完成，读[数据管理](references/data-management.md)、[结果规范](schemas/result.schema.json)、[权益 B08–B12](references/benefit-guide.md)和[新品记录](references/new-release-guide.md#记录观察与结论) | 只读有效批次，查重、拆分、编号，按类型跨场查漏，定稿标题和分组，更新映射和引用 | 六个顶层字段齐备，展示文字已按 Q322 定稿，临时 ID 只留在工作文件。冲突回查来源 |
| 08 校验与复核 | 07 或已有 JSON，读[结果规范](schemas/result.schema.json)、[跨记录校验](references/validation-rules.md)、[权益 B13–B14](references/benefit-guide.md)、[新品 NR01–NR17](references/new-release-guide.md#逐型号验收)及[验收要求](references/delivery-guide.md) | 逐项双向核对权益与证据，核对截图，运行 [validate.py](scripts/validate.py)，复查展示文字、来源、商品身份及取舍并保存清单 | 有 Error 或必要检查未完成时暂停正式交付。Warning 复核后可交付 |
| 09 报告生成 | 08 通过，读[交付指南](references/delivery-guide.md) | 仅用 [render.py](scripts/render.py) 和[正式模板](assets/report-template.html)从同版 JSON 生成离线 HTML，禁止自行增加页面元素 | 按 Q321、Q322、Q327、Q330、Q331 离线核对英文、分组、券条款、商品起价、新品阶段色块、型号权益和查询链接。Subcampaigns 保留子活动名称、链接和档期，不展示子活动条件段。生成失败时按 Q290 处理 |
| 10 交付归档 | 08 通过，09 有结果，读[交付指南](references/delivery-guide.md) | 核对资源及入口，按任务打包、汇报、归档 | 两份正式文件和配套资源验收完成才结案。HTML 失败时只交合格 JSON 及配套证据，继续记录未交项 |

**Q330 · 卡片底部查询按钮。** 活动卡片的 Benefits 和 Products 默认收起。新品卡片直接展示有日期或权益的阶段。每张活动和新品卡片底部都直接显示一个 `View Emails on Milled` 按钮。按[交付指南](references/delivery-guide.md)离线检查品牌、市场和完整档期参数。查询链接不写入 JSON，不作为证据。

### 本地执行

在本 Skill 目录运行。以下命令中的路径替换为本次文件的实际路径。`0.6.0-draft`、`0.7.0-draft` 和 `0.8.0-draft` 须先按[变更记录](references/changelog.md)迁移到新文件，再校验并复核。当前版本直接校验。

```sh
python3 scripts/validate.py /path/to/result.json
```

自动校验只处理确定性规则。依[验收指南](references/delivery-guide.md)复核原文及警告后再运行以下命令。

```sh
python3 scripts/render.py /path/to/result.json
```

渲染只用 Python 标准库，默认生成同目录的 `report.html`。校验依赖见[工具策略](references/tool-strategy.md)。官网取证整体不可用时保存断点并说明原因，暂缓正式报告。部分受限时可交付已验收的结果并告知缺口。若仅缺渲染能力，先交合格 JSON 与所引截图，标明部分交付并保留补生成任务。

## 交接与纠错

- 每个任务跟踪执行、校验、交付三种状态，数据源覆盖另记。只安装 Skill 时，仓库根目录下的示例和测试案例可选读，不影响执行。阶段间的依赖、暂停、跳过和回退见[任务管理](references/task-management.md)。
- 只在关键节点和重大异常汇报。报实际完成量与已知总量，不估算整体百分比。用户预览时标出暂定判断，默认继续。
- 调整范围或修订证据后，按[数据管理](references/data-management.md)追踪影响。处理受影响的批次，再做全量校验。保留旧版正式结果。
