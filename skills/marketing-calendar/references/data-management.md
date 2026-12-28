# 原始缓存、工作批次与数据合并

初始化、续调或修订时查第 1 节。阶段 04–06 按第 2 节写工作批次，07 按第 3 节合并。修正已完成的批次再查第 4 节。执行进度统一写入[任务管理指南](task-management.md)定义的 `working/progress.json`。

## 1. 确定版本和复用范围

**Q240、Q244 · 本地目录。** 仅同品牌、同市场的任务可共享原始缓存。调研判断、批次、正式编号和交付物各版本独立。下例为虚构的 Example Power 美国站，使用 `America/Los_Angeles` 时区，按常规模式调研 2026 年 1 月。

```text
cache/ExamplePower/US/
└── wayback/
    ├── indexes/
    ├── snapshots/
    └── images/

runs/ExamplePower/US/2026-01-01_2026-01-31/20260301T100000Z/
├── working/
│   ├── progress.json
│   ├── wayback/
│   ├── campaigns/
│   ├── new_releases/
│   ├── merge_index.json
│   └── id_map.json
└── delivery/
```

`20260301T100000Z` 是执行开始时刻。同一任务断点续调沿用原目录，直接复用已完成结果不另建版本。增量更新、全量重调和深度升级各建新版本。保留历次正式结果，新版本失败时说明失败情况，勿覆盖或冒用旧结果。默认取符合请求且已通过验收的最新版本。

工作文件路径相对 `working/`，缓存路径相对工作区，正式截图相对 `delivery/`。下文示例约定内部文件格式，遵循 Q301，不改变[正式结果规范](../schemas/result.schema.json)。

**Q241、Q242 · 重新界定检索范围。** 先按[任务管理指南](task-management.md)区分直接复用、续调、更新和重调。规则版本有变先查[变更记录](changelog.md)。

| 本次需求 | 补查与重算 |
| --- | --- |
| 常规升级为深度 | 重查官网索引，补齐相关页面所有不同版本和原缺口。结合全部证据重判活动、日期和商品价格，完整校验 |
| 时间范围重叠 | 用新的市场当地调研期，前后各扩 7 天，跨界继续定向追溯。核对全窗口官网索引，补采新范围与遗漏。重判跨期场次、延期、新品阶段和价格。禁止直接拼接各月结果 |

**Q243 · 按来源判定是否可复用。** 不统一设置到期天数。新调研或更新时按下表处理。原始缓存不能代替对当前范围、深度和规则的判断。

| 资源 | 先核对再使用 |
| --- | --- |
| Wayback 索引 | 重新查当前检索窗口的索引和分页，保留历史版本，核对新增条目、截断及未查全范围 |
| 官网快照、历史图片 | 原始 URL、实际归档时间和内容完整性须匹配。图片按其自身归档版本核对，网页回放时的跳转仍按[取证指南](wayback-guide.md)判断 |
| 缺损文件、请求失败 | 保存原始失败记录。按[工具策略](tool-strategy.md)补查受影响部分。缺失未恢复时记录覆盖缺口 |

**Q247 · 并发写入。** 主 Agent 先找出重叠的资源，每份原始数据由一名 Agent 采集。其他人先做不重叠的工作。写完并验证来源、完整性后才共享。失败由主 Agent 统一重试或改派。无法可靠协调时串行处理重叠部分。

**Q245、Q246 · 保留和清理。** 默认长期保留本地资料、索引和来源。仅按用户指定的品牌、市场、来源或时段清理。先检查相关任务的进度、批次引用、历史结果及截图和报告依赖。列明受影响任务及原因，默认保护仍被引用或无法确认可删除的文件，用户明确要求强制清理时才移除受保护项。

## 2. 每批完成后立即保存

**Q256 · 原始资料与上下文。** 将官网完整 HTML、页面资源和截图保存到对应缓存。缓存、截图、链接和日志均排除账号信息、登录链接、Cookie、令牌及其他凭据。筛掉重复导航和页脚前，先提取其中有关的链接与证据。只在影响事实判定时读取脚本和样式。保留 Banner 文案、适用条款及其上下文，按板块读取商品。证据冲突或依据不足时回查原文、图片和渲染效果。

**Q259、Q260 · 一批一文件。** 04–06 的目录依次为 `wayback`、`campaigns`、`new_releases`。每个目录从 `batch_001.json` 独立递增。主 Agent 为同一目录分配互不冲突的批号。将内容写完、读回并核对后，更新 `progress.json` 中对应的 `batches[batch_id]`，登记状态、当前有效文件、依赖批次和修订记录。恢复时从有效文件及检查点继续。未校验的结果只留在工作区。

**Q261、Q262 · 批次格式与临时编号。** 每份批次是一个 JSON 对象。表中字段必填，除明确允许外不用 `null`。空集合写 `[]`，无值的可选字段省略。

| 字段 | 类型与取值 |
| --- | --- |
| `batch_id`、`stage` | 字符串。`stage` 取上述三个目录名之一，批次标识由目录名和批号构成，在一次执行内唯一。修订沿用同一标识 |
| `brand`、`market`、`rules_revision` | 字符串。取本次任务的品牌、市场和该批实际使用的规则版本 |
| `date_range` | 对象。`start`、`end` 必填，写本批涉及的市场当地日期 `YYYY-MM-DD`，未知端可用 `null`。不据此推断活动生效日期 |
| `created_at` | 带时区偏移或 `Z` 的时间字符串，记录写入时刻 |
| `source_refs` | 字符串数组。列出该批的原始资料缓存路径，保留可回查的来源。没有取得内容时允许空数组，在 `issues` 记请求 URL 和原因 |
| `records` | 对象数组。每个待编号对象用字符串 `temp_id` 唯一标识，业务字段依记录类型沿用正式规范的名称和类型，未取得的字段暂可省略并说明缺口。引用用目标的临时 ID，合并前不得当作正式数据 |
| `issues` | 对象数组。每项含必填字符串 `reason`、`note`，可选字符串 `temp_id` 定位记录。需要进入覆盖缺口的项目，另按相应来源规范保留日期、来源或缺失字段等信息 |

临时编号由对象类别、批号、批内序号组成。官网证据用 `EVD`，活动用 `CAM`，新品用 `REL`，销售组合用 `ITM`。同类对象在所属阶段首次编号，其他阶段复用该临时引用。型号、销售组合等不同类型即使正式编号相同，也按类型分别查找。

**阶段 04 的 `wayback/batch_001.json`** 保留原始快照中的开始日依据。以下两个批次演示同一条证据如何支持一场促销。

```json
{
  "batch_id": "wayback-B001",
  "stage": "wayback",
  "brand": "Example Power",
  "market": "US",
  "date_range": {"start": "2026-01-04", "end": "2026-01-04"},
  "created_at": "2026-03-01T10:05:00Z",
  "rules_revision": "Q1-Q331",
  "source_refs": ["cache/ExamplePower/US/wayback/snapshots/20260104180000-terms.html"],
  "records": [{
    "temp_id": "EVD-B001-001",
    "type": "campaign_terms",
    "url": "https://power.example/winter/terms",
    "snapshot_url": "https://archive.example/20260104180000/power.example/winter/terms",
    "captured_at": "2026-01-04T10:00:00-08:00",
    "excerpt": "Winter Power Sale starts January 4, 2026."
  }],
  "issues": []
}
```

**阶段 05 的 `campaigns/batch_001.json`** 依赖 `wayback-B001`。该批仅提取开始日，其他字段在合并时从相应批次逐项核实。

```json
{
  "batch_id": "campaigns-B001",
  "stage": "campaigns",
  "brand": "Example Power",
  "market": "US",
  "date_range": {"start": "2026-01-04", "end": "2026-01-04"},
  "created_at": "2026-03-01T10:10:00Z",
  "rules_revision": "Q1-Q331",
  "source_refs": ["cache/ExamplePower/US/wayback/snapshots/20260104180000-terms.html"],
  "records": [{
    "temp_id": "CAM-B001-001",
    "level": "L1",
    "name": "Winter Power Sale",
    "start": {"date": "2026-01-04", "basis": "explicit", "evidence_id": "EVD-B001-001"}
  }],
  "issues": []
}
```

## 3. 阶段 07 按需合并

**Q330 · 正式结果。** 只写 `metadata`、`campaigns`、`new_releases`、`evidence`、`decisions` 和 `coverage` 六个顶层字段。`coverage` 只记录 `wayback` 的状态和缺口。卡片底部的查询链接由模板生成，不写入工作批次或正式结果。

**Q268 · 先建轻量索引。** 阶段 04–06 完成后，从 `batches` 列出的有效文件提取索引。按批处理并保存合并进度，切换上下文后先核对有效版本。文件缺失或版本不符时回查，切勿将原版和修订版一并读入。

`working/merge_index.json` 为对象数组，每项的 `temp_id` 和 `file` 是必填字符串，分别为记录标识和有效批次路径。`key` 是用于查找相似记录的必填字符串，按对象采用名称、型号与套装构成、原始 URL 和归档时间等。可选的 `date` 为已知当地日期字符串，未知时省略。索引字段不写 `null`。原始资料可沿 `file` 查批次的 `source_refs`。

```json
[
  {"temp_id": "EVD-B001-001", "file": "wayback/batch_001.json", "key": "https://power.example/winter/terms 20260104180000", "date": "2026-01-04"},
  {"temp_id": "CAM-B001-001", "file": "campaigns/batch_001.json", "key": "Winter Power Sale", "date": "2026-01-04"}
]
```

索引只用于找候选。分批读回候选对象的完整记录，核对跨批、跨日关系和证据。按[活动识别](campaign-rules.md)、[字段取舍](decision-rules.md)决定归并、拆分或排除。不要凭相同名称、日期或共享链接合并。处理完全部批次再分配正式编号。

**Q263、Q264 · 保存映射。** 将结果写入 `working/id_map.json`。这是对象数组，每项必填 `temp_id`、`final_id`、`action`、`reason`。字段均为字符串，唯一的例外是排除时 `final_id` 必须为 `null`。`action` 取 `keep`、`merge`、`split` 或 `exclude`，`reason` 说明取舍及依据。通过索引定位对应批次，原批次不回填正式编号。示例中最终应有 `C01.start.evidence_id = E01`。

```json
[
  {"temp_id": "EVD-B001-001", "final_id": "E01", "action": "keep", "reason": "保留 1 月 4 日官网条款原文"},
  {"temp_id": "CAM-B001-001", "final_id": "C01", "action": "keep", "reason": "E01 明确给出 Winter Power Sale 的起日"}
]
```

- **合并。** 不同临时记录确属同一对象时，保留一行 `keep`，其余 `merge` 指向同一正式编号。排除的对象不进入正式记录，保留原因。按业务规则另记必要的缺口。
- **拆分。** 官网条款明确将 Early Access 与正式促销列为独立营销阶段时，同一临时编号可有多行 `split`，每行一个目标和对应依据。逐项重判商品、价格和玩法的归属，禁止整批复制。可选关联无法确定时按 Schema 留空，必填关联待复核，未解决不得交付。
- **替换。** 仅更新待校验副本。重建父子、延期、阶段、双向新品关系、商品与取价位置、日期及证据、决策和缺口引用。逐批组装六个正式字段，确认没有临时 ID 或内部路径，执行[全量校验](validation-rules.md)。校验及[交付](delivery-guide.md)通过后归档全部工作文件。

### Q324–Q327 · 合并同场权益

按[权益整理指南 B08–B12](benefit-guide.md)逐场核对所有有效批次。先统一玩法类型，再对照其他场次查漏，最后定稿英文标题及分组。合并、拆分、移出或排除时，在工作底稿注明原候选、去向、事实依据和理由。重排后核对 `decisions[].field` 的路径仍指向正确记录。

在 `0.9.0-draft` 中，玩法、通用券条款和批量起价的 `evidence_ids` 首项放主证据，随后放其余采纳依据，替换为正式编号后去重。日期端点及 `offers[]` 仍逐项使用 `evidence_id`。被否决的冲突值和依据按 Q51 留在 `decisions[]`。

### Q331 · 合并新品观察

按[新品指南](new-release-guide.md)核对发布、型号、受众和来源时刻。按型号归并同阶段的复核结论，结论不同则分行。只合并同一观察时点、同一事实的重复取证，保留口号不同版本及页面位置。将 `observations`、`phase_reviews` 的型号、证据和相关活动改为正式编号，保留首条主证据。同步更新推定窗口两端的证据、取舍字段路径及双方促销关系。不要把观察写回阶段起止。

合并[横幅和配置证据](new-release-guide.md#官网横幅与配置补证)时，来源页与原图各留 ID 和实际时间。证据类型按原内容选择，如 `release_banner`、`product_page`。同一来源可支持多项观察，明示截止与倒计时归零分行。搜索推荐、商品页和分类页各自比较，保留承载页 URL 和所查变体，用 `placement` 与英文 `summary` 交代范围。不能按相同金额或相近时刻合并窗口。

### Q322

**在阶段 07 写好英文展示字段。** 组装 `result.json` 时，逐项对照[正式模板](../assets/report-template.html)。展示文字使用英文，包括默认收起、点击或悬浮后才出现的内容。与用户沟通的语言不影响报告语言。

| 展示范围 | 生成 JSON 时核对的字段 |
| --- | --- |
| 页头与双时间轴 | `metadata.brand`、`market`、主促与子促的 `name`、新品名称、型号名和阶段名 |
| 新品详情 | `phase_reviews[].summary`、`observations[].summary`、`placement` 和 `audience`。表述区分计划、当日所见、推定和缺证。官网原文存入 `evidence[].excerpt` |
| Benefits | `mechanics[]` 的独立标题 `title`、`reward`、`eligibility`、`scope`、`action`、`conditions[]`、`periods[].label`、各档 `tiers[]` 的奖励与条件。分类用 `type`，排序分组用 `group` |
| Coupon Terms | `coupon_terms.conditions[]` 和 `coupon_terms.periods[].label`。仅单项权益适用的条款跟随该项 |
| Products | 主布局和补充布局的商品板块名、商品名（含 `bulk_prices[]` 引用的型号），普通报价、秒杀及每日轮换中的套装组成、轮次标识和报价条件 |
| View Emails on Milled | `metadata.brand` 用作搜索关键词。国家市场的 `metadata.market` 使用 ISO 3166-1 两位国家代码，如 `US`、`GB`。日期取活动或新品自己的档期 |

优先使用经核实的英文原文。玩法、奖励及适用条件等可整理的文字由 Agent 依据证据直接写成简明英文，保留数量、门槛、时限、例外和适用范围。日期、货币、数字和枚举仍按 Schema 存储。保留品牌、型号、优惠码、URL 及证据引用的准确性。不得编造内容填补缺失值。

对要求逐字保留的官网展示字段，遵循[官方活动名](decision-rules.md)规则。遇到非英文原文，先查同一对象的官方英文原文。无法同时满足来源和语言要求时，保留原始资料，列出具体字段路径及原因，交阶段 08 复核。不得伪造官方英文名、用译文冒充原件或清空字段绕过校验。

主促和子促的 `campaigns[].conditions[]` 仅保留在 JSON。权益和商品报价各自的 `conditions[]` 仍需英文。证据摘录、取舍、覆盖缺口无需英文化。不要将内部说明复制到展示字段。

## 4. 修订与重新合并

**Q265 · 修订批次。** 在原目录保留 `batch_001.json`，依次另存完整的 `batch_001_r01.json`、`batch_001_r02.json`。保留该批可沿用的临时 ID，新对象使用未占用的序号。将文件及修订理由写入 `revisions`，复核通过后才切换唯一的 `active_file`。修订未通过时保留原文件供回查，已确认有误的数据不得继续用于正式交付。

**Q266、Q267 · 逐层追踪影响。** 从 `progress.json` 的批次依赖，沿原始来源、批次临时引用和 `id_map.json`，查到正式字段、关联与取舍依据。无需另建依赖文件。重建受影响的索引和映射，并更新进度中的文件路径与状态。

| 变化 | 至少回查 |
| --- | --- |
| 活动改期、拆分或合并 | 子活动、玩法、报价、新品、相关 ID 和全部引用 |
| 价格或条件 | 普通最低价、批量起价、秒杀轮次、取价证据和取舍 |
| 权益或通用用券规则 | 归属和拆合、标题、门槛、对应奖励及时段、多证据引用、受影响的字段路径 |
| 新品阶段、观察或结论 | 型号归属、受众、证据时点与切换窗口、阶段起止、整体日期、促销关系及期外展示 |
| 原始证据 | 使用该证据的所有字段及直接和间接判断 |

按[任务管理指南](task-management.md)回退相关阶段。影响范围不明时重新做全量分析。即便只修一个批次，也须重跑全量结构及跨记录校验。
