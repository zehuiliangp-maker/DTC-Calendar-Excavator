# P08 首轮 · EcoFlow 美国站 2026 年 1 月常规实测

2026-12-24 执行。Q317 选择 A，按 [Skill 入口](../skills/marketing-calendar/SKILL.md) 的常规深度调研。使用 `0.1.0-alpha.1`、`Q1-Q316` 和 [Schema `0.6.0-draft`](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/87be366/skills/marketing-calendar/schemas/result.schema.json)。本次选择只确定测试深度。

**首测当时为部分交付。** 六个已知页面均由 1 月首页独立发现。官网确认 7 场主促、6 场子促销和 40 项玩法。JSON 验收有 3 项警告。[离线 HTML](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/5e56272374846878ae95ca269c8c0226713d8e76/examples/report.html) 与 ZIP 的后续验收见文末。

## Q318 · 首轮报告样本

首测验收文件固定在 [85b44eb](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/85b44eb/examples/result.json)。[Q323 时的样本](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/87be366/examples/result.json)在此基础上补入商品卡链接并整理为英文，保留 `metadata.is_example: false`、`Q1-Q316` 和原有缺口。[首轮 JSON](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/5e56272374846878ae95ca269c8c0226713d8e76/examples/result.json) 的权益重整见文末。1 月 JSON 和 HTML 已从当前目录移除，本页固定链接到历史提交。当前样本见 [P08 第二轮三品牌报告](../README.md#报告样本)。后续独立复测仍要先锁定官网发现清单，再打开这份样本对照。

用这份数据核对促销层级、跨月日期、商品位置、报价、证据及缺口。本页记录历史实测。使用当前工具复现前，先按[迁移步骤](../README.md#迁移旧版结果)生成新版文件。

## 首页发现与活动判定

按 `America/Los_Angeles` 查询 2025 年 12 月 25 日至 2026 年 2 月 7 日。先检查美国站的导航、轮播、活动页、集合页和站点地图，将主促及新品判断写入独立清单。冻结时已读 172 份首页和 101 份其他页面，其中 1 月首页 121 份，覆盖 27 天。之后才打开[历史对照](ecoflow-us-2026-01.md)和[六个样本](fixtures/ecoflow-us-2026-01.json)。

只按冻结前在当地 1 月首页主体中找到的入口计分，保留影响市场、资格和页面内容的参数。下表每行可从当月首页回查到对应专题。

| 1 月首页存档 | 美国站专题与主活动 | 当地档期 | 最高宣传优惠 |
| --- | --- | --- | --- |
| [1 月 1 日](https://web.archive.org/web/20260101135626id_/https://us.ecoflow.com/) | [C01 · Start the New Year with Serious Power](https://web.archive.org/web/20260102131207id_/https://us.ecoflow.com/collections/power-bank) | 2025-12-31 至 01-11，两端推定 | 57% |
| [1 月 1 日](https://web.archive.org/web/20260101135626id_/https://us.ecoflow.com/) | [C02 · Ecoflow Backup Power Deals](https://web.archive.org/web/20260102131204id_/https://us.ecoflow.com/pages/power-solution-deals) | 01-01 至 01-03 | 65% |
| [1 月 4 日](https://web.archive.org/web/20260104094128id_/https://us.ecoflow.com/) | [C03 · EcoFlow New Year Sale](https://web.archive.org/web/20260104094134id_/https://us.ecoflow.com/pages/new-year-sale-2026) | 01-04 至 01-15 | 65% |
| [1 月 10 日](https://web.archive.org/web/20260110124813id_/https://us.ecoflow.com/) | [C06 · Save $500 on Installation](https://web.archive.org/web/20260116042905id_/https://us.ecoflow.com/pages/installation-subsidy?ref=navi) | 01-09 至 02-15，起日推定 | $500 |
| [1 月 12 日](https://web.archive.org/web/20260112111805id_/https://us.ecoflow.com/) | [C07 · Power Up the New Year](https://web.archive.org/web/20260129000508id_/https://us.ecoflow.com/collections/power-bank) | 01-12 至 02-01 | 三件中最低价一件免单 |
| [1 月 16 日](https://web.archive.org/web/20260116121508id_/https://us.ecoflow.com/) | [C08 · Winter Storm Sale](https://web.archive.org/web/20260117040636id_/https://us.ecoflow.com/pages/home-backup-sale) | 01-16 至 01-28 | 65% |
| [1 月 29 日](https://web.archive.org/web/20260129113331id_/https://us.ecoflow.com/) | [C11 · EcoCredits Monthly Madness](https://web.archive.org/web/20260201193920id_/https://us.ecoflow.com/pages/ecocredits-monthly-madness) | 01-29 至 02-01 | 68% |

**已知页面命中 6/6，遗漏 0。** RAPID 集合页承载了两场主题和规则不同的活动，因此有七行。样本只衡量已知页面的发现能力，无法估计整月全部活动的召回率。另核对了直播、团购、身份折扣和翻新商品页，未用直播预告、常设优惠或目录名推断独立档期。DELTA Pro Ultra X 的[早鸟延期](https://web.archive.org/web/20260101073633id_/https://us.ecoflow.com/)明示截至 12 月 31 日。未确认 1 月新品发布节点，未把商品上的 NEW 标签当作开售日。

- [C01 首次](https://web.archive.org/web/20260101051345id_/https://us.ecoflow.com/)和[末次](https://web.archive.org/web/20260112071056id_/https://us.ecoflow.com/)有效展示换算到当地日期后分别为 12 月 31 日和 1 月 11 日。[C06 首次展示](https://web.archive.org/web/20260109130909id_/https://us.ecoflow.com/)可证安装补贴已上线。未核对 2 月 8–15 日的后续商品报价。
- C07 的 RAPID 旧条款和[首页文案](https://web.archive.org/web/20260202072708id_/https://us.ecoflow.com/)写到 1 月 31 日。专题主图和后续会员页同一优惠的条款都写到 2 月 1 日。按 Q23、Q24 保留一场及两种截止日的证据。
- C08 满赠区写着 $2,500+，条款要求单笔超过 $2,500。恰好达到该金额不符合条件。1 月 28 日后仍可回放的专题页没有改变条款截止日。
- 首页 CDX 在扩展窗口返回 242 条，240 条成功 HTML。后台补查完成后，1 月共核对 150 份成功首页快照，冻结时的命中数保持不变。1 月 17 日、19–21 日无首页快照。此次读到了 1 月 14 日的首页和专题页，也续查了集合索引与站点地图。官网覆盖仍为 `partial`。

## 验收记录

| 项目 | 核对结果 |
| --- | --- |
| 结构和关系 | Ajv 按 Draft 2020-12 校验整份文件，结合一次性检查与人工复核。统一同组合报价中的名称及数组路径后，重验为 0 项错误、3 项警告。8 项日期比较因端点缺失跳过 |
| 证据与价格 | 381 条证据来自 27 份归档，回查实际时间、网址及原文片段。31 项取舍。115 种销售组合，253 条普通报价、35 条限时价。逐条核对板块、商品位置、快照及价格 |
| 重点复核 | Q209 的 C04 有两组不同价格未确认轮次。P004 为 $1,699 和 $1,599，P071 为 $4,099 和 $3,999，均保留原值和空轮次。Q179 的两块 220W 双面板套装仅一组标明 NextGen，P035 与 P101 保留独立编号 |
| 原文抽查 | 除重点复核外，回看 3 场主促、3 场子促、4 项玩法、20 条报价。无可抽查的新品。冬季会员价只有条款，未采入隐藏价格 |
| 时间与上下文 | 从启动到验证 JSON 压缩包用时 13 分 36 秒。341 份官网 HTML 共 348,204,199 字节，原文落盘后分批读取。未取得准确的上下文 token 用量，文件字节数仅表示处理规模 |
| 交付 | 本地 JSON 408,645 字节。ZIP 仅含已验收的 JSON，试解压后逐字节一致。未生成 HTML，未验收完整交付包。Q318 将已验收 JSON 纳入仓库，原始缓存和内部工作文件保留在本地 |

## Q319–Q320 · 补核商品链接及离线交付

本次从已经验收的实测数据继续，复查商品位置并重做校验、渲染和交付。官网覆盖沿用首测，未重跑全月发现。

| 项目 | 复核结果 |
| --- | --- |
| 归档定位 | 逐一对照 18 个布局快照的实际归档时间、板块、商品顺序、标题和已选配置。52 个主布局板块、25 个补充板块，共 397 个有价商品位置 |
| 商品链接 | 205 个商品页链接、158 个带变体参数的商品链接、5 个来自已选选项的链接。163 个变体与同卡结账控件一致。19 个位置只有购物车链接，10 个只有结账控件，均不猜测详情页。未核验当前在售情况 |
| 数据一致性 | `6ce979b` 仅增加 368 个可选 `url`。当时去掉这些字段并使用原格式序列化后，与 `85b44eb` 逐字节一致。未改变报价、场次、日期、证据和缺口 |
| 校验 | [validate.py](../skills/marketing-calendar/scripts/validate.py) 以常规深度运行，0 错误、2 项 Q209 警告、5 项缺端点的顺序检查跳过。脚本只计实际执行的规则，首测另有人工比较。Q179 的 P035 与 P101 在原卡片上的代际表述仍不同，人工保留这项警告及独立编号 |
| 报告 | Chromium 离线检查 1440 和 390 像素两种视口，逐个打开 7 张活动卡片，核对 6 个子活动、40 项权益、展开及收起、价格和链接。288 条不同报价中 259 条用直链、29 条用取价证据。普通价在多个板块复用后共显示 317 行，288 行直链、29 行快照。未请求外部资源 |
| 交付 | 报告内嵌 JSON 与源数据一致，重复渲染字节一致。本样本无引用截图，ZIP 仅含 `result.json` 和 `report.html`。试解压后两份文件与原件逐字节一致 |

## Q321 · English report regression

The January sample now uses English copy and keeps review notes in the JSON. All 381 source records, 288 prices, dates and product links match `6ce979b`. The rendered file matches the template after restoring its four placeholders.

Offline Chromium checks at 390 and 1440 pixels covered all seven campaign cards, six subcampaigns, 40 benefits and 317 price links. Each discount appeared once in its box. No campaign eligibility paragraphs appeared above Subcampaigns. The checks included expanded content, accessible labels and tooltips. Both files extracted from the ZIP matched the originals. Rendering again produced identical HTML.

## Q322 · 英文数据与子活动展示

样本 JSON 与 `9ccb5e9` 逐字节一致。当时自动检查 0 错误，原有两项 Q209 警告不变。在临时副本的签到条件中插入中文，`validate.py` 报告 Q322 和具体字段路径，输入未被修改。原样本重复渲染结果一致，解压后的 JSON 和 HTML 与仓库文件一致。

390 和 1440 像素离线核对 6 个子活动名称和链接、5 个已知档期。未知日期未补写。8 条子活动条件保留在 JSON，页面不显示这些段落。40 项权益、28 条商品条件和 317 行报价链接均与修改前一致。

## Q323 · 卡片底部的 Milled 查询

离线打开 7 张主活动卡片，逐一核对 `View Emails on Milled` 链接。C03 查询 EcoFlow、美国市场、2026-01-04 至 2026-01-15，C01 与 C06 分别保留跨年和跨月的完整档期。打开卡片不请求 Milled。

首轮新品入口仅用临时数据验证。三品牌实测见 [P08 第二轮](../PROGRESS.md#p08-第二轮实测记录)。

## Q324–Q327 · 用已有证据复核权益

按照 [Benefit Guide](../skills/marketing-calendar/references/benefit-guide.md) 重审同一批 381 条证据。未补采外部资料。对照 `87be366`，保留原活动档期、布局、288 条报价（253 条普通价、35 条秒杀价）、覆盖缺口及新品列表。更新权益及相关取舍，采用 `0.7.0-draft` 和 `Q1-Q327`。

| 主活动 | 原玩法数 | 当前权益数 | 复核要点 |
| --- | --- | --- | --- |
| C01 | 1 | 1 | 核对独立标题和适用条件 |
| C02 | 7 | 6 | 通用用券规则移到 Coupon Terms |
| C03 | 10 | 9 | 通用券期限与签到奖券期限分开。E140 的推荐奖励须满足首单条件，不能按 E129 单独承诺注册奖励 |
| C06 | 1 | 1 | E080 只确认减免截止日，E082 支持加购服务后自动抵扣。其他活动不沿用此条件 |
| C07 | 2 | 2 | 保留各自限制和退款条件 |
| C08 | 12 | 10 | 单列通用券条款。E303、E304 的 4 个型号批量起价移到商品板块。E226 的赠品门槛为严格大于 $2,500 |
| C11 | 7 | 7 | 将件数和折扣逐档对应。现有报价已含的起价不重复收录 |

[JSON](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/5e56272374846878ae95ca269c8c0226713d8e76/examples/result.json) 自动检查 0 错误。保留 P071、P004 的两项 Q209 轮次警告。6 项 Q210 缺端点，仅跳过区间顺序比较，其中新增一项为 C06。旧版 `0.6.0-draft` 对照样本仍通过，保留原有两项警告和 5 项跳过。

[HTML](https://github.com/zehuiliangp-maker/DTC-Calendar-Excavator/blob/5e56272374846878ae95ca269c8c0226713d8e76/examples/report.html) 重复生成结果一致。Chromium 在 320、390、768 和 1440 像素离线打开全部 7 张主活动卡片。逐场核对默认收起、36 项标题和展开内容、3 组通用券条款、4 个额外批量起价、317 行报价及 Milled 入口。未发现横向溢出、脚本报错或外部资源请求。旧版数据在新旧模板中的 7 张活动卡内容一致。
