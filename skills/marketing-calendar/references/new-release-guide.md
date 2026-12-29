# 新品时间线取证指南 · Q331

阶段 04 收集官网证据，06 按型号整理新品，与 05 核对配套促销。07 合并，08 按 NR01–NR17 复核，09 对照正式报告。

**每款都查三个阶段，实际经历可以重叠或跳过。** 有些新品直接上市，有些预订时已有优惠，有些开售后仍享早鸟。查不到某一段时保留查证结论，不凑齐三个区间。对同一型号和受众，分别追踪宣传与权益、购买与履约。

| 分析阶段 | 要回答的问题 |
| --- | --- |
| Pre-launch · `pre_launch` | 用户何时看到什么口号，能否订阅、预约或锁定资格，能得到什么？官宣日另查 |
| Launch Offers · `launch_offers` | 何时可预订整机、何时已开售？每档新品优惠对应哪些人和型号，何时开始、退出？ |
| Regular Sales · `regular_sales` | 何时首次观察到常规销售、恢复常规价和正常履约？能否确定实际切换日？ |

## 逐字段选择证据

先限定市场、型号、配置、受众、渠道、动作及版本，再按下表逐项查。某条款只写提前购期限，就只用于提前购。没有专属条款时，官网正文也能明示日期。快照按其中保存的内容判断，存档里的条款仍属 P0。

| 优先级 | 官网依据 | 能采纳到哪一步 |
| --- | --- | --- |
| P0 | 新品专属有效条款、分档规则 | 逐端采用明确覆盖的日期、资格、权益和限制。区分获取、使用、领奖和履约 |
| P1 | 专题、FAQ、官方公告、商品页、核实归属与版本的横幅原图等直接声明 | 保留原文限定。公告署期可证官宣，未来安排只证计划，型号明确的截止语可证该档结束 |
| P2 | 历史快照的直接状态 | 记录该时点实际可见的口号、按钮、选项、库存或优惠。核对隐藏模块、过期页和异日素材 |
| P3 | 同页前后快照 | 比较同一选项的变化。互斥状态可缩小切换窗口，不能证明中间每天的状态 |
| P4 | 其他官网页面交叉验证 | 用同期首页、活动卡、分类页复核。已核实的同款搜索推荐配置对销售状态至多提供旁证。不同入口分别记时 |
| P5 | 元数据、URL、索引、原始配置 | 先作线索。可复算的倒计时仅计算所指事件。推荐字段可追踪配置自身的变化，不据此认定前台成交条件 |

高优先级缺字段时继续查下一层。遇到矛盾先核对更正、延期和有效版本，区分计划和实际、不同批次及适用对象。同场现行条款与横幅日期相左时按 [Q23](decision-rules.md) 取条款，保留横幅候选及取舍理由。条款版本无法判定或同一事实仍无法取舍时保留双方原文与候选，暂停采纳该项。按 [Q43](decision-rules.md) 排除邮件、Milled、站外众筹、经销商及用户帖子。

### 按待查字段选入口

| 待查事实 | 优先查看 | 继续补查 |
| --- | --- | --- |
| 预热开始 | 指定型号的预告日期 | 专题、首页或活动页首次出现，保留观察时刻 |
| 宣传口号 | 同期专题首屏及其归档原图 | 追查首页、博客轮播和其他活动页新品模块，按位置与版本分别摘录 |
| 预热权益 | 参与规则及适用对象 | 订阅、预约表单及弹窗，再核 FAQ 和脚注 |
| 官宣、预售 | 官方公告的署期和对应事件原文 | 同款商品页与新品合集，核实预售计划是否执行 |
| 正式开售 | 官方明确说明已开售的日期 | 当时的购买选项及限制，结合首页和分类页复核 |
| 各档优惠结束 | 该档有效条款 → 官网同档明示（含原图）→ 能绑定并复算该端的倒计时 | 仍缺截止时比对同款前后版本，只记退出窗口。检查延期、续档 |
| 价格变化 | 同款可见商品页、活动卡和分类页分别对照 | 同一变体的搜索推荐配置只辅助定位待查时段 |
| 常销与履约 | 转常销声明、同款下单和供货说明 | 另一时点的完整页面、分类页和普通促销页。价格变化不足以确认正常履约 |

条款齐全时逐项提取，再用前台回放核对执行情况。条款只覆盖部分阶段时锁定有依据的端点，再定向补查其余端点。没有条款时从适用的 P1 声明开始。按待查事实选择依据，P0–P5 不跨字段机械排序。例如，已绑定截止事件的倒计时能给出计算时刻，两次页面观察只能限定状态变化窗口。

## 官网横幅与配置补证

先写下缺的是**宣传原文、优惠期限、页面改价还是正常履约**。按缺项选择下列路径，取到某一字段即可单独采纳。对同一份快照，图上明示的截止日可用 P1，口号在该位置出现用 P2，页面代码里留存的旧价格仍只属 P5。

### 从官网页面追到横幅原图

1. **找入口。** 专题缺档或正文没有口号时，回查目标市场首页、博客轮播、活动页和商城。定位具体幻灯片，核对是否启用、展示位置、桌面或手机版、点击去向与对应系列。沿 `src`、`srcset`、懒加载属性、CSS 背景或变量（如 `--eco-img-pc`）取该位置实际引用的图片 URL。跨域 CDN 须能从官网追到原图。相邻轮播项的链接不能借用。
2. **验版本。** 查该 URL 的历史存档，打开图片回放（如 Wayback 的 `im_`），核对最终地址、实际归档时刻、响应类型和图像内容。按 [Q72](wayback-guide.md) 分别记录页面与原图。时间接近仍须匹配素材路径、版位和产品。异日图片不倒填页面当日，重复文件的哈希相同也只能证实内容一致。文件名、替代文本、OCR 结果或实时加载图不能代替归档原图。若只能核实官网引用了该版配图，就只说明引用位置和图中文字，不声称所有终端均实际展示。
3. **逐句采纳。** 对照原图核读标题、副标题、按钮、脚注与限定词。原图和来源页各建证据，图中文字以原图为主证据，来源页佐证位置及归属。只有能追溯到预热期的文字才归预热。沿按钮另查表单、参与对象、奖励与兑现条件。`Get Early Access` 单独不能证明折扣、锁价或保证赠礼。系列早鸟的明示日期只给对应档，超早鸟、其他型号专享礼、预订和发货另查。

### 从可见优惠核对倒计时

1. **定位计时对象。** 先读同一型号选项旁的标题、截止语、按钮与脚注，再在该版 HTML 的内联数据中找到对应模块。按页面实际渲染逻辑核对父模块和计时器开关。区分新品优惠、开卖倒数、全站大促、领券和抽奖。BLUETTI 的 `backendPageData.isOpenPromotional` 与 `promotionalInfo.isOpenCountdown` 要在促销模块内核对，不能用另一个商品字段 `isCountdown` 代替。
2. **还原时刻。** 保存字段路径、原值、单位和时区依据。检查 `countdownStartTime`、`countDownEndTime` 等字段，区分 Unix 秒和毫秒，先还原 UTC，再按 `metadata.timezone` 换算当地日期和当时的夏令时偏移。无偏移的本地时间须另证时区，相对倒数须有可靠历史基准。回放重置、零值、关闭模块、过期残留和无法归属的数字不用于推算。
3. **分别记录。** 有效条款或正文已给出截止日时采用明示日，计时器只作核验。可复算的归零时刻另记 `kind=countdown`、`basis=calculated`。缺少明示时，只有确认该计时器控制本档截止才可据此计算该端，配套促销按 [Q18](decision-rules.md) 处理。零点是否紧接最后有效一分钟要有依据，不机械减一天。组件启用时间不补首发日，归零不证明同步改价或开始常销。向后查续档、延期及购买限制。

### 从站内搜索推荐追踪改价

1. **锁定单品。** 先用目标商品页确认市场、型号、单机或套装、SKU 与变体 ID。再查同站、同期、正文正常的其他页面所带的全站搜索模块。承载页可以卖另一件商品，必须核对推荐项本身。区分币种、金额单位、售价与划线价、会员与公开价。
2. **还原同一条推荐。** 查历史 HTML 的内联对象或页面初始化数据。BLUETTI 可从 `window.__HEADER_V5_SEARCH_CONFIG__` 或 `loaderData.root.globalConfig` 找到 `newSearchConfigInfo.productRecommends`。还原转义和数组引用，在同一项内核实 `variantID`、`price`、名称和状态。不能凭相邻字符串拼接型号和价格。
3. **核对启用条件。** 按同版页面逻辑核实搜索和商品推荐开关、单项状态。以 BLUETTI 为例，`isOpen` 和 `isOpenProductRecommend` 均为真时，另一个入口的 `isOpenRecommend=false` 不能否定商品推荐。字段名和取值按各站版本核实。排除 404 模板、返回成功但正文报错的页面、停用项、其他市场和回放时实时注入的值。
4. **分别比较。** 单次可记配置当时的值（`observed`），在 `placement` 标出搜索配置。跨页须确认同一全站模块、变体、适用条件和字段含义。按实际时刻找最后一次旧值和随后第一次新值，回查中间及同日版本，尽量用另一份成功快照复核。两端可比才给**配置变化**记 `inferred` 窗口。单次缺项、交错回退或版本不同步时保留各次观察，不能强行选出一次切换。
5. **回到前台。** 分别比较商品页、活动卡和分类页。推荐窗口可以指引补查，不能替换或截短这些窗口。只有独立依据支持时才加候选日并写明理由。搜索价格不写入活动 `offers`、`bulk_prices` 或 `max_discount`，也不能单独证明早鸟退出、结账价、正常供货或常销起点。

## 八步取证

1. **确认产品 · Identify the Product**　核对品牌、市场、代际、官方名称、别名、旧路径及型号选项。区分单机与套装、旧款返场和异地上市。`New Arrival` 先作线索。按 [Q6–Q9](campaign-rules.md) 和 Q63–Q65，同一系列有共同发布依据才合并，分批标适用型号，不同系列分开。优先用官方标题，无标题按规范生成型号或系列发布名。
2. **寻找官网来源 · Discover Official Sources**　按 [Wayback 指南](wayback-guide.md) 将当地调研期两端各扩 7 天。品牌站和商城都查，沿首页、站点地图、专题、活动页底部、公告栏、合集和商品页追踪跳转与带参数版本。用型号搭配 `coming soon`、`notify me`、`reserve`、`deposit`、`pre-order`、`early bird`、`available now` 及当地说法检索。搜索摘要只定位。
3. **提取明示日期 · Extract Explicit Dates**　逐句标记“什么型号、谁、做什么、哪一天”。分开记官宣、计划、实际开放、优惠生效、预计发货或到货。记录原网址、实际回放、带时区观察时间、页面位置、原文及证据 ID。后来发布的官网回述可补早期日期。现行文章的署期与访问时间分别保存，不能伪作当日存档。
4. **逆查预热 · Trace Pre-launch**　从已知节点回看更早入口、首屏、表单和脚注。按位置和版本保留主标题、副标题、卖点及按钮原文，记录首次、末次观察。口号可并存或沿用，换文案不拆发布。悬念广告须有后续揭晓或明确链接才能归款。分别查参与动作、金额、可退或抵扣、对象、奖励、限额和兑现期限。通知、锁价、抽奖机会与保证赠品逐项取证，常设订阅框须另证关联。
5. **逐档查新品优惠 · Trace Launch Offers**　对照同款可见选项、专题与条款。买券、锁资格和预订整机分开。通用加购按钮不能抵消明确预订或售罄提示。逐档核对首发礼、早鸟、会员资格、排除项、起止及上档延续情况。仅见改价不认定换档。按[权益指南](benefit-guide.md)区分参与、兑用和申领，已领券仍可用不代表还能领取。
6. **比较历史快照 · Compare Historical Snapshots**　缺开始向前查，缺结束向后查。先比同页、同型号和受众，再查其他官网页及期外条款。按缺项[核对横幅与配置](#官网横幅与配置补证)，补查同日切换和中途返场。若 5/8 晚仅登记，5/10 早已可预订，回查两次观察之间的版本，不能直接填 5/9。未加载、无快照、首页换图和单个标签消失都不能证明退出。
7. **辨认日常销售 · Identify Regular Sales**　先查明确转常销的声明。没有时核对末档新品权益是否退出、完整商品页能否正常购买及履约，再用商城列表或另一时点的完整版本交叉验证。排除延期、续档和分人群先行后，记首次有充分依据的观察日，准确起点可未知。直接上市也要核对购买和履约证据。普通大促可与常销并存。只有恢复常规价或可以接单时就只记该事实，缺货、等候发货或优惠截止次日都不能单独确定常销。查到转换依据即可停止追踪普通销售。
8. **复查缺口 · Review Evidence Gaps**　按型号逐项核对下表。缺证时携字段、受众、窗口和候选 URL 从 06 返回 04。已有直接依据且无冲突，或按深度查尽可读版本且无新线索时结束该项。未完成时按[工具策略](tool-strategy.md)保留断点。分别记录索引失败、无存档、回放失败、缺模块、时间错位和访问限制，在 `coverage.wayback.gaps[]` 写范围、URL、型号和受影响字段。原文没给日期只说明语义局限，不能报成无存档。

## 记录观察与结论

按[结果规范](../schemas/result.schema.json)写入每条 `new_releases[]`。下面三组数组均须保留。每条可核实发布至少有一个阶段或一条观察。只有观察时允许 `stages: []`，不为画点造日期。

### 发布阶段与整体边界

- `stages[]` 保留已核实的 `teaser`、`announcement`、`pre_order`、`official_launch`、`early_bird`，逐条列 `product_ids`。只知开售日只填开始端。缺端用 `{"date":null,"basis":"unknown","evidence_id":null}`，阶段端点仍冲突时用 `conflict` 且两值为空。购买状态、口号与常销等细节写观察，不新增阶段类型。
- **Q66**　整体起止逐端优先用明确覆盖本次发布的新品条款，否则按已知阶段最早开始或最晚结束填 `calculated`，引用贡献该极值的同侧证据。缺候选留 `unknown`。观察、计划、推定窗口和常销跟踪均不参与计算。不得套用促销 Q2、Q19、Q20，也不用调研边界封口。
- **Q9、Q67**　确认配套促销时复用实际承载优惠的 L1 或 L2，双方 `campaign_ids`、`new_release_ids` 互引。早鸟阶段必填 `campaign_id`，其他阶段或观察有明确关联时可填。只见预订不造促销。按[报价规则](decision-rules.md)只在促销侧记录活动页明示价，新品侧保留档位和条件。

### 独立观察

`observations[]` 每条记录一项事实。必填 `phase`、`kind`、`product_ids`、`summary`、`basis`、`evidence_ids`。按需补 `placement`、`audience`、`campaign_id`。主证据在首位，补充依据随后列出。不同观察日、文案、受众或状态分开，不能拼成一段连续有效期。

| `basis` | 时间处理 |
| --- | --- |
| `observed` | 不填 `date`。把首条证据的 `captured_at` 转为 `metadata.timezone` 的当地日。同日变化核对具体时刻 |
| `planned`、`explicit`、`calculated` | 必填目标日 `date`（YYYY-MM-DD）。分别对应计划、官网明示、可复算事件。只写“1 月中旬”时保留原意和看到该预告的观察日，不填 1/15 |
| `inferred` | 至少给出候选 `date` 或切换窗口 `window`。仅此类可加窗口。`from_evidence_id` 和 `to_evidence_id` 依次指向严格先后的两次观察，均列入本条 `evidence_ids`。两者兼有时，候选日须在窗口的当地日期内 |

按 Q51 在 `decisions[]` 记录推定、计算、冲突及特殊取舍的字段路径、依据、候选和理由。每份 `evidence[]` 留原始 `url`、实际 `snapshot_url`、`captured_at` 和 `excerpt`。摘录保留文字、关联路径或关键配置原值，换算过程写进 `reason`。仅供排查的错误页若已编号，只在 `alternatives` 引用，不放入 `selected_evidence_ids` 或窗口。原图链接不代替本地截图。

**英文用语。** `kind` 从规范的 `releaseObservation` 枚举选取，如 `slogan`、`registration`、`pre_order`、`regular_price`。下表为常用表达。按 [Q322](data-management.md#q322) 在 07 写好英文 `summary`，包含事实与关键限制。口号保留对应版本，证据摘录保留原文。

| 事实 | 可用表达 |
| --- | --- |
| 节点 | Teaser, Announcement, Registration, Reservation, Pre-order, Official Launch, Regular Sales |
| 优惠与价格状态 | Super Early Bird, Early Bird, Launch Offer, Launch Exclusive, Launch Gift, Launch Offer Ended, Regular Promotion, Regular Price |
| 购买与履约 | Coming Soon, Available for Pre-order, Available Now, In Stock, Ready to Ship, Backorder, Sold Out, Out of Stock, Estimated Shipping |
| 权益 | Launch Notification, Early Pricing Information, Early Access, Exclusive Discount, Reservation Discount, Deposit Credit, Price Lock, Giveaway Entry, Free Gift, Bonus Points, Extended Warranty, Price Protection |

例如，以下观察保留中奖的不确定性。型号与证据编号为示意，实际使用本次发布中的编号。观察日取 E285 的当地日，不补抽奖开始日。

```json
{
  "phase": "pre_launch",
  "kind": "giveaway_entry",
  "product_ids": ["APEX200"],
  "basis": "observed",
  "summary": "Subscribe for a chance to win prizes.",
  "placement": "Launch page sign-up form",
  "evidence_ids": ["E285"]
}
```

时间表述区分 `From Nov 5`、`Ends Nov 18`、`Planned for Nov 4`、`Observed on Nov 5`、`Est. Dec 1`、`Between Nov 30 and Dec 2` 和 `Date Unknown`。这些是展示语义，不能填进日期字段。期外依据可以复核期内结论，时间轴仍按原调研期标点。

### 每款三项结论

`phase_reviews[]` 每项必填 `phase`、`product_ids`、`status`、`summary`、`evidence_ids`。每个型号在三阶段各出现一次。结论、限制和依据相同才合写。摘要用英文说明已确认的范围、具体缺项及原因。仅 `not_observed`、`unknown`、`not_applicable`、`not_checked` 可在无可引依据时用空证据列表。

| 状态 | 何时用 |
| --- | --- |
| `confirmed` / `observed` / `inferred` | 有直接依据确认、仅在特定时点看到、仅有推定。即使阶段已确认，仍要逐端标明未知 |
| `not_observed` / `confirmed_absent` | 所查范围内未见 / 官网明确说明没有。不能用前者推导后者 |
| `unknown` / `conflict` | 关键资料不足以判断 / 同一事实的有效证据仍矛盾 |
| `not_applicable` / `not_yet_reached` | 有依据说明不适用 / 截至核对时明确尚未到达。不能只因调研结束就判断阶段尚未来临 |
| `not_checked` | 尚未检查，如旧版迁移。保留待查项，不能算作新调研已完成复核 |

### 缺少某一阶段

- 只见官宣时保留 Announcement。查过开售前可用的入口仍未见独立预热，标 `not_observed`。开售前存档不足，标 `unknown`。只有官网明确排除预热才用 `confirmed_absent`。三种情况都不补 Teaser，不给官网从未说明的权益赋值。
- 只有预热口号时保留口号，说明未见具体奖励。没有预售或早鸟依据时跳过相应节点，继续追查正式开售、其他首发权益和常销。若已核实新品直接上市，可只保留正式开售或常规销售观察，不建虚构促销。
- 只见一般商品页、无法核实属于此次新品发布时，保留工作线索，不建立正式发布。已核实发布而调研期内仍在预售时，保留未闭合的日期和该时点证据，分别判断常销尚未进入或资料不足。跨期跟进不修改原调研范围。

## 逐型号验收

阶段 08 先按[跨记录校验](validation-rules.md)检查结构与引用，再从结论追到原文、从原文反查遗漏。每项给出事实或缺口，不能以填满日期为目标。

| 编号 | 复核问题 |
| --- | --- |
| NR01 | 预热是否有独立依据？只有官宣时是否保留了区别？ |
| NR02 | 每版预热口号的原文、位置、对应型号和观察时间是否可查？ |
| NR03 | 预热权益的动作、资格、所得和限制是否对应？是否把机会写成保证？ |
| NR04 | 正式官宣日是否有公告原文？是否排除了网页元数据与抓取时间误用？ |
| NR05 | 是否分别核实预约、付费锁资格、预订商品及其日期？ |
| NR06 | 何时首次确认已可购？有无把计划、加购或预计发货当成实际开售？ |
| NR07 | 超早鸟、早鸟、首发优惠和首发礼各有哪些独立依据？ |
| NR08 | 每档的起止、对象、条件和促销关联是否分别核对？ |
| NR09 | 末档何时退出？能否排除延期或下一档？ |
| NR10 | 何时首次观察到常销？是否区分观察日和实际转换日？ |
| NR11 | 恢复常规价有何依据？是否误推为恢复现货？ |
| NR12 | 各型号销售与履约是否一致？分化时是否拆分适用范围？ |
| NR13 | 日期、文案、权益能否逐项追溯至本市场原文和版本？ |
| NR14 | 缺失项是否有原因、已查范围和可继续的线索？ |
| NR15 | 使用横幅原图时，能否从同版官网位置和点击链接追到原图？是否分记两次归档，按原文限定阶段与档位？ |
| NR16 | 使用倒计时时，能否按有效模块、原值、单位和时区复算？是否分开明示截止、归零及改价？ |
| NR17 | 使用搜索推荐时，是否逐端确认有效页面、同一模块和同一变体？是否排除错误模板并与商品页、分类页及履约分开？ |

### 美国站实例 · 2026 年太平洋时间

- **EcoFlow RIVER Gen4**　[11/4 官宣][river]预告 11/24 预售，[260][r260] 和 [520][r520] 当日页面均可验证，预售开始采用 11/24。两款同日均见超早鸟，优惠起点另查。12/8 的 [260][r260dec] 已标普通早鸟，[520][r520dec] 仍是超早鸟。抽奖期不能补早鸟期限，预计发货不能补常销起点。
- **BLUETTI Apex 200**　[9/24][apexsep] 已见 “Start Small. Scale Big. Power More.”，[10/22][apexoct] 才核实订阅抽奖机会。11/4 是计划，[11/5][apexnov] 已见可购。[商品页][apexend] 明示超早鸟 11/18 截止，[11/19][apexearly] 与 [11/30][apexlate] 的普通早鸟仅证当日状态。[12/7][apexdec] 首见常规价接单，仍须等待发货，常销切换日待证。

下表的编号取自各品牌美国站样本。按链接可分别核对页面、图片和配置。时间均为 PST。

| 补查入口 | 采纳结果 | 仍不能确认 |
| --- | --- | --- |
| RIVER Gen4 · [E1292 博客轮播][riverhost] 11/24 08:57:07 → [E1293 原图][riverimg] 08:57:08 | 系列链接与图片路径相符。“Smallest in Its Class. Outsized Performance.” 见于预订当日。“Early Bird Ends Dec. 31” 明示系列早鸟截止。C24 按 Q2 推定 11/24 开始，R03 系列早鸟开始仍未知 | E1294 次日同图不证明连续展示。不能把口号前移至预热，也不能让超早鸟、预订一起在 12/31 结束 |
| DELTA Gen4 · [E1289 页面][deltahost] → [E1290 原图][deltaimg] | 11/12 “Get Early-Bird Access” 已在 11/4–12/7 优惠期内 | 10/15 的站点地图、通用首单 5% 和后来的横幅均不能证明此前有专属预热权益 |
| Elite 200 mini · [E548 单机优惠][elitetimer]，E549、E550 复核 | “Ends Dec. 15 at 11:59 PM PST” 记 `explicit` 12/15。毫秒值 `1797408000000` 对应 12/16 08:00 UTC，即 00:00 PST，另记 `calculated` 12/16 | 12/9 计时开始不能推翻 12/8 已可购买的观察。[12/22][elitelate] 残留旧配置不能证明延期，页面仍提示延迟发货 |
| Apex 200 · 单机 `50933675655387` | 搜索推荐 $1,149 → $1,199（[E543][apexs1] 11/30 至 [E544][apexs2] 12/1），再到 $1,399（[E546][apexs3] 12/5 至 [E547][apexs4] 12/6） | 卡片与商品页的窗口分别为 11/30–12/2、12/5–7。12/1、12/6 仅为改价候选日 |
| Elite 200 mini · 单机 `51070774477019` | 搜索推荐 $799 → $899（[E551][elites1] 12/14 15:18:17 至 [E553][elites2] 12/17 00:16:08）。E552 虽更早出现 $899，却是 404 模板，排除 | 分类页窗口仍为 12/10–19。结合优惠截止可推定 12/16 为改价候选日，无法确认结账切换时刻或常销起点 |

例如，最后一行的搜索窗口单独记录如下。E554、E555 复核新值。候选日另随分类页依据记录，避免把两个渠道的观察拼成一个窗口。

```json
{
  "phase": "regular_sales",
  "kind": "regular_price",
  "product_ids": ["R04"],
  "basis": "inferred",
  "placement": "Site search recommendation data, standalone option",
  "summary": "The search recommendation returned to the reference price between Dec 14 and Dec 17. The checkout change remains undated.",
  "evidence_ids": ["E551", "E553", "E554", "E555"],
  "window": {"from_evidence_id": "E551", "to_evidence_id": "E553"}
}
```

[river]: https://www.ecoflow.com/us/blog/ecoflow-unveils-delta-gen4-and-river-gen4-series-delivering-longer-lasting-power-in-smaller-lighter-designs
[r260]: https://web.archive.org/web/20261124165713id_/https://us.ecoflow.com/products/river-260-gen-4
[r520]: https://web.archive.org/web/20261124165713id_/https://us.ecoflow.com/products/river-520-gen-4
[r260dec]: https://web.archive.org/web/20261208123356id_/https://us.ecoflow.com/products/river-260-gen-4?utm_campaign=river4&utm_sourcce=YouTube&utm_medium=social
[r520dec]: https://web.archive.org/web/20261208123356id_/https://us.ecoflow.com/products/river-520-gen-4?utm_source=YouTube&utm_medium=social&utm_campaign=river4
[apexsep]: https://web.archive.org/web/20260924085748id_/https://www.bluettipower.com/pages/prime-day
[apexoct]: https://web.archive.org/web/20261022073234id_/https://www.bluettipower.com/pages/apex-200-expandable-power-station
[apexnov]: https://web.archive.org/web/20261105154800id_/https://www.bluettipower.com/products/apex-200-expandable-power-station
[apexend]: https://web.archive.org/web/20261116055055id_/https://www.bluettipower.com/products/apex-200-expandable-power-station
[apexearly]: https://web.archive.org/web/20261119160317id_/https://www.bluettipower.com/pages/black-friday
[apexlate]: https://web.archive.org/web/20261130180747id_/https://www.bluettipower.com/pages/black-friday
[apexdec]: https://web.archive.org/web/20261207190100id_/https://www.bluettipower.com/products/apex-200-expandable-power-station
[riverhost]: https://web.archive.org/web/20261124165707/https://www.ecoflow.com/us/blog/usb-a-vs-usb-c-whats-the-difference
[riverimg]: https://web.archive.org/web/20261124165708im_/https://ecoflow-service-us-prod.oss-us-west-1.aliyuncs.com/website/user/multimedia/2108454336097284097/1795416194961/blog.webp
[deltahost]: https://web.archive.org/web/20261112102255/https://www.ecoflow.com/us/blog/sodium-ion-batteries-cost-effective-lithium-alternative
[deltaimg]: https://web.archive.org/web/20261112102257im_/https://ecoflow-service-us-prod.oss-us-west-1.aliyuncs.com/website/user/multimedia/2108454336097284097/1793786859224/US%20BrandSite%20Blog%20Banner.png
[elitetimer]: https://web.archive.org/web/20261210090744/https://www.bluettipower.com/products/elite-200-mini-portable-power-station
[elitelate]: https://web.archive.org/web/20261222235656/https://www.bluettipower.com/products/elite-200-mini-portable-power-station
[apexs1]: https://web.archive.org/web/20261130192408/https://www.bluettipower.com/products/bluetti-b4810-lifepo-battery-51-2-v-100-ah
[apexs2]: https://web.archive.org/web/20261201091321/https://www.bluettipower.com/products/rvsolar-rv-solar-system?id=68da82e64197d774e9a80366&variant=47637191393499
[apexs3]: https://web.archive.org/web/20261205160211/https://www.bluettipower.com/products/elite-300-portable-power-station?id=6a61cf1850a297923bd87c5d&variant=49004091605211
[apexs4]: https://web.archive.org/web/20261206141029/https://www.bluettipower.com/products/apex-300-home-battery-backup
[elites1]: https://web.archive.org/web/20261214231817/https://www.bluettipower.com/products/apex-200-b300k
[elites2]: https://web.archive.org/web/20261217081608/https://www.bluettipower.com/products/home-backup-power-ac500
